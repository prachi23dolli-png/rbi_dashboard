"""
app_v2.py
---------
India Macro Pulse Dashboard — Institutional Edition
Clean, reorganized layout for maximum readability.

Run with:  streamlit run app_v2.py

Architecture:
  market_data      → live prices & history
  rbi_data         → mock RBI operations
  liquidity_engine → net liquidity + regime
  inr_stress       → INR composite stress score
  retail_impact    → EMI / inflation / purchasing power
  signals          → macro commentary
  charts           → Plotly visualisations

Layout:
  § 1  Macro Conditions Overview
  § 2  RBI Liquidity & INR Stress
  § 3  Institutional Flows & Forex
  § 4  Fixed Income & G-Sec
  § 5  Equity Markets & Sector Rotation
  § 6  Retail Impact Simulator
  § 7  Macro Signals & Outlook
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

# ── Page config — MUST be first Streamlit call ───────────────────────────────
st.set_page_config(
    page_title="India Macro Pulse",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Module imports ────────────────────────────────────────────────────────────
from modules.market_data       import get_market_data
from modules.rbi_data          import get_rbi_liquidity_data, get_rbi_liquidity_history
from modules.liquidity_engine  import analyse_liquidity
from modules.inr_stress        import calculate_inr_stress
from modules.retail_impact     import calculate_retail_impact
from modules.signals           import generate_signals
from modules.charts            import (
    chart_usdinr, chart_brent, chart_nifty,
    chart_liquidity_score, chart_inr_stress_score,
    chart_rbi_liquidity_corridor, chart_net_liquidity_trend,
    chart_inr_component_radar,
)
from modules.fii_dii           import get_fii_dii_data
from modules.forex_reserves    import get_forex_reserve_data
from modules.gsec_engine       import get_gsec_data
from modules.sector_model      import sector_sensitivity_model
from modules.prediction_engine import generate_predictions
from modules.liquidity_squeeze import liquidity_squeeze_probability
from modules.heatmaps          import (
    sector_heatmap,
    heatmap_macro_pressure,
    BG_COLOR, PAPER_COLOR, GRID_COLOR, TEXT_COLOR, FONT_FAMILY,
)

# ═══════════════════════════════════════════════════════════════════════════════
#  CSS — dark finance terminal skin
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@300;400;500;600&family=IBM+Plex+Sans:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'IBM Plex Sans', sans-serif;
    background-color: #05070B;
    color: #D6E2F0;
}

.stApp {
    background:
        radial-gradient(circle at top right, rgba(0,200,255,0.05), transparent 25%),
        radial-gradient(circle at bottom left, rgba(0,229,160,0.04), transparent 25%),
        #05070B;
}

section[data-testid="stSidebar"] {
    background-color: #0B1118;
    border-right: 1px solid #17212D;
}

/* ============================================
   SECTION HEADERS
============================================ */

.section-header {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 15px;
    font-weight: 600;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: #F4F7FB;
    border-bottom: 1px solid #1C2735;
    padding-bottom: 8px;
    margin-top: 28px;
    margin-bottom: 16px;
}

.section-header-sm {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 12px;
    font-weight: 500;
    letter-spacing: 0.10em;
    text-transform: uppercase;
    color: #7A96B0;
    border-bottom: 1px solid #182433;
    padding-bottom: 6px;
    margin-top: 18px;
    margin-bottom: 12px;
}

/* ============================================
   DASHBOARD TITLE
============================================ */

.dash-title {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 34px;
    font-weight: 700;
    color: #F4F7FB;
    letter-spacing: -0.02em;
}

.dash-subtitle {
    font-size: 12px;
    color: #7A96B0;
    letter-spacing: 0.10em;
    text-transform: uppercase;
    margin-top: -2px;
}

/* ============================================
   METRIC CARDS — Compact
============================================ */

[data-testid="stMetric"] {
    background: linear-gradient(180deg, #0C121A 0%, #0A0F16 100%);
    border: 1px solid #182433;
    border-radius: 8px;
    padding: 12px 14px;
    min-height: 100px;
    box-shadow: 0 0 0 1px rgba(255,255,255,0.02);
}

[data-testid="stMetricLabel"] {
    color: #7A96B0 !important;
    font-size: 12px !important;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    font-family: 'IBM Plex Mono', monospace;
    font-weight: 500;
}

[data-testid="stMetricValue"] {
    color: #F4F7FB !important;
    font-size: 20px !important;
    font-family: 'IBM Plex Mono', monospace !important;
    font-weight: 600;
}

[data-testid="stMetricDelta"] {
    font-size: 10px !important;
    font-family: 'IBM Plex Mono', monospace !important;
}

/* ============================================
   SIGNAL BOXES
============================================ */

.signal-box {
    background: linear-gradient(180deg, #0D141D 0%, #0A1018 100%);
    border: 1px solid #1B2735;
    border-left: 4px solid #00C8FF;
    border-radius: 8px;
    padding: 14px 16px;
    margin-bottom: 10px;
    line-height: 1.7;
    font-size: 12px;
}

.signal-label {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 10px;
    color: #7A96B0;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    margin-bottom: 5px;
}

/* ============================================
   CARDS
============================================ */

.info-card {
    background: linear-gradient(180deg, #0D141D 0%, #0A1018 100%);
    border: 1px solid #1B2735;
    border-radius: 8px;
    padding: 16px;
    margin-bottom: 12px;
}

/* ============================================
   EXPANDERS
============================================ */

details {
    background: #0D141D;
    border: 1px solid #1B2735 !important;
    border-radius: 8px;
    padding: 6px;
}

/* ============================================
   TABLES
============================================ */

[data-testid="stDataFrame"] {
    border: 1px solid #182433;
    border-radius: 8px;
    overflow: hidden;
}

/* ============================================
   DIVIDER
============================================ */

hr {
    border-color: #182433;
    margin-top: 18px;
    margin-bottom: 18px;
}

/* ============================================
   STATUS TAG
============================================ */

.status-tag {
    display: inline-block;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    padding: 3px 10px;
    border-radius: 3px;
    border: 1px solid;
}

/* ============================================
   TWO-COLUMN METRIC ROW
============================================ */

.metric-pair {
    display: flex;
    justify-content: space-between;
    padding: 6px 0;
    border-bottom: 1px solid #182433;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 12px;
}

.metric-pair .label { color: #5A738A; }
.metric-pair .value { color: #F4F7FB; font-weight: 600; }

/* ============================================
   SCROLLBAR
============================================ */

::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: #0A0F16; }
::-webkit-scrollbar-thumb { background: #1F2C3D; border-radius: 3px; }

</style>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  SIDEBAR — User inputs for Retail Impact Simulator
# ═══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("""
    <div style='font-family: IBM Plex Mono, monospace; font-size: 11px;
                letter-spacing: 0.12em; color: #7a96b0; text-transform: uppercase;
                border-bottom: 1px solid #1e2a3a; padding-bottom: 8px; margin-bottom: 16px;'>
      Retail Impact Inputs
    </div>
    """, unsafe_allow_html=True)

    loan_amount = st.number_input(
        "Outstanding Loan (₹)",
        min_value=0, max_value=10_000_000,
        value=2_500_000, step=100_000,
        help="Your total outstanding home/auto/personal loan principal.",
    )
    sip_amount = st.number_input(
        "Monthly SIP (₹)",
        min_value=0, max_value=500_000,
        value=10_000, step=1_000,
        help="Your monthly SIP investment amount.",
    )
    import_exposure = st.slider(
        "Import Exposure (% of spend)",
        min_value=0, max_value=80,
        value=20, step=5,
        help="Estimate what % of your monthly expenditure is on imported goods.",
    )

    st.markdown("---")
    st.markdown("""
    <div style='font-family: IBM Plex Mono, monospace; font-size: 10px; color: #4a6070; line-height: 1.7;'>
    Data: yfinance (live) + RBI liquidity operations<br>
    Yields: simulated (India 10Y)<br>
    Frequency: Daily refresh<br><br>
    ⚠ For research use only.<br>
    Not investment advice.
    </div>
    """, unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  DATA LOADING (cached for 5 minutes)
# ═══════════════════════════════════════════════════════════════════════════════
@st.cache_data(ttl=300, show_spinner=False)
def load_all_data():
    latest, hist          = get_market_data()
    rbi                   = get_rbi_liquidity_data()
    rbi_hist              = get_rbi_liquidity_history(30)
    liquidity_res         = analyse_liquidity(rbi["operations"])
    inr_res               = calculate_inr_stress(
        dxy      = latest.get("DXY",      104.5),
        brent    = latest.get("Brent",     85.0),
        usdinr   = latest.get("USDINR",    84.3),
        india10y = latest.get("India10Y",   7.18),
    )
    signals = generate_signals(
        liquidity_regime = liquidity_res.regime,
        inr_regime       = inr_res.regime,
        liquidity_score  = liquidity_res.score,
        inr_score        = inr_res.score,
        india10y         = latest.get("India10Y", 7.18),
    )
    fii_data    = get_fii_dii_data()
    forex_data  = get_forex_reserve_data()
    gsec_data   = get_gsec_data()

    # ── Derived computations ────────────────────────────────────────────────────
    # Prediction engine
    pred = generate_predictions(
        inr_stress_score = inr_res.score,
        liquidity_score  = liquidity_res.score,
        dxy              = latest.get("DXY", 104.5),
        brent            = latest.get("Brent", 85.0),
        india_10y        = latest.get("India10Y", 7.18),
        fii_flow_score   = fii_data.flow_score,
        reserve_score    = forex_data.reserve_score,
        carry_score      = gsec_data.carry_score,
        gsec_bond_stress = gsec_data.bond_stress_score,
    )

    # Liquidity squeeze
    squeeze = liquidity_squeeze_probability(
        liquidity_score = liquidity_res.score,
        dxy             = latest.get("DXY", 104.5),
        brent           = latest.get("Brent", 85.0),
        inr_stress      = inr_res.score,
        india_10y       = latest.get("India10Y", 7.18),
    )

    # Sector analysis
    sector_result = sector_sensitivity_model(
        liquidity_score = liquidity_res.score,
        brent           = latest.get("Brent", 85.0),
        inr_stress      = inr_res.score,
        india_10y       = latest.get("India10Y", 7.18),
        rate_hike_prob  = 30.0,
    )

    return {
        "latest":    latest,
        "hist":      hist,
        "rbi":       rbi,
        "rbi_hist":  rbi_hist,
        "liq":       liquidity_res,
        "inr":       inr_res,
        "signals":   signals,
        "fii_data":  fii_data,
        "forex_data": forex_data,
        "gsec_data": gsec_data,
        "pred":      pred,
        "squeeze":   squeeze,
        "sector_result": sector_result,
    }

with st.spinner("Loading macro data…"):
    data = load_all_data()

    latest        = data["latest"]
    hist          = data["hist"]
    rbi           = data["rbi"]
    rbi_hist      = data["rbi_hist"]
    liq           = data["liq"]
    inr           = data["inr"]
    signals       = data["signals"]
    fii_data      = data["fii_data"]
    forex_data    = data["forex_data"]
    gsec_data     = data["gsec_data"]
    pred          = data["pred"]
    squeeze       = data["squeeze"]
    sector_result = data["sector_result"]


# ═══════════════════════════════════════════════════════════════════════════════
#  HEADER
# ═══════════════════════════════════════════════════════════════════════════════
col_logo, col_refresh = st.columns([6, 1])
with col_logo:
    st.markdown("""
    <div class='dash-title'>📡 India Macro Pulse</div>
    <div class='dash-subtitle'>Institutional Liquidity &amp; INR Monitoring Engine</div>
    """, unsafe_allow_html=True)
with col_refresh:
    if st.button("⟳ Refresh", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

st.markdown(f"""
<div style='font-family: IBM Plex Mono, monospace; font-size: 10px; color: #3a5060;
            margin-top: 4px; margin-bottom: 12px;'>
  {rbi["as_of"]} &nbsp;|&nbsp; {signals.risk_flag}
</div>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  EXECUTIVE SUMMARY — Compact KPI row
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown(
    "<div class='section-header'>Executive Summary</div>",
    unsafe_allow_html=True,
)

e1, e2, e3, e4, e5, e6 = st.columns(6)
net_liq_cr = rbi.get("net_liquidity", 0)

with e1:
    st.metric("Liquidity Regime", liq.regime,
              delta=f"Score: {liq.score:.0f}/100")
with e2:
    st.metric("INR Stress", f"{inr.score:.0f}/100",
              delta=inr.regime, delta_color="inverse")
with e3:
    st.metric("USD/INR", f"₹{latest.get('USDINR', 84.3):.2f}",
              delta=f"DXY: {latest.get('DXY', 104.5):.1f}")
with e4:
    st.metric("Brent Crude", f"${latest.get('Brent', 85.2):.1f}",
              delta=f"India 10Y: {latest.get('India10Y', 7.18):.2f}%")
with e5:
    st.metric("30D Regime", pred.macro_regime_30d,
              delta=pred.regime_confidence)
with e6:
    st.metric("Institutional Flow", fii_data.flow_regime,
              delta=f"Score: {fii_data.flow_score:.0f}")


# ═══════════════════════════════════════════════════════════════════════════════
#  MACRO PRESSURE HEATMAP RIBBON
# ═══════════════════════════════════════════════════════════════════════════════
st.plotly_chart(
    heatmap_macro_pressure(
        inr_stress       = inr.score,
        liquidity_score  = liq.score,
        gsec_bond_stress = gsec_data.bond_stress_score,
        squeeze_score    = squeeze.squeeze_score,
        fii_flow_score   = fii_data.flow_score,
        reserve_score    = forex_data.reserve_score,
        carry_score      = gsec_data.carry_score,
        rate_hike_prob   = pred.rate_hike_prob,
    ),
    use_container_width=True,
    config={"displayModeBar": False},
)


# ═══════════════════════════════════════════════════════════════════════════════
#  § 1 — MACRO CONDITIONS OVERVIEW
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown(
    "<div class='section-header'>§ 01 — Macro Conditions Overview</div>",
    unsafe_allow_html=True,
)

mc1, mc2, mc3 = st.columns([1, 1, 1])

with mc1:
    st.plotly_chart(
        chart_liquidity_score(liq.score),
        use_container_width=True,
        config={"displayModeBar": False},
    )

with mc2:
    st.plotly_chart(
        chart_inr_stress_score(inr.score),
        use_container_width=True,
        config={"displayModeBar": False},
    )

with mc3:
    # ── Key metrics card ────────────────────────────────────────────────────
    st.markdown("<div class='info-card'>", unsafe_allow_html=True)
    st.markdown("<div class='signal-label'>Key Market Levels</div>", unsafe_allow_html=True)

    st.markdown(f"""
    <div class='metric-pair'><span class='label'>Nifty 50</span><span class='value'>{latest.get('Nifty', 22350):,.0f}</span></div>
    <div class='metric-pair'><span class='label'>Bank Nifty</span><span class='value'>{latest.get('BankNifty', 47800):,.0f}</span></div>
    <div class='metric-pair'><span class='label'>India 10Y Yield</span><span class='value'>{latest.get('India10Y', 7.18):.2f}%</span></div>
    <div class='metric-pair'><span class='label'>FII Flow Score</span><span class='value'>{fii_data.flow_score:.0f}/100</span></div>
    <div class='metric-pair'><span class='label'>Squeeze Risk</span><span class='value'>{squeeze.squeeze_score:.0f}/100</span></div>
    <div class='metric-pair'><span class='label'>Carry Score</span><span class='value'>{gsec_data.carry_score:.0f}/100</span></div>
    """, unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

# ── Regime scale strip ─────────────────────────────────────────────────────────
st.markdown("<div class='section-header-sm'>Liquidity Regime Scale</div>", unsafe_allow_html=True)
regimes = [
    ("Severe Deficit",  "#ff2b2b", liq.regime == "Severe Deficit"),
    ("Deficit",         "#ff7b5e", liq.regime == "Deficit"),
    ("Neutral",         "#f0c040", liq.regime == "Neutral"),
    ("Moderate Surplus","#4dd9ac", liq.regime == "Moderate Surplus"),
    ("Excess Liquidity","#00e5a0", liq.regime == "Excess Liquidity"),
]
cols = st.columns(5)
for i, (label, color, active) in enumerate(regimes):
    with cols[i]:
        border = f"2px solid {color}" if active else "1px solid #1e2a3a"
        bg = f"rgba({int(color[1:3],16)},{int(color[3:5],16)},{int(color[5:7],16)},0.15)" if active else "#0f1623"
        st.markdown(f"""
        <div style='border: {border}; background: {bg}; border-radius: 4px;
                    padding: 6px 10px; text-align: center;
                    font-family: IBM Plex Mono, monospace; font-size: 11px;
                    color: {color if active else "#4a6070"};
                    font-weight: {"600" if active else "400"};'>
          {label}
        </div>
        """, unsafe_allow_html=True)

# ── Overall macro narrative ─────────────────────────────────────────────────────
narrative_color = "#00e5a0" if liq.score >= 50 and inr.score < 55 else "#f0c040"
st.markdown(f"""
<div class='signal-box' style='border-left-color: {narrative_color};'>
  <div class='signal-label'>Macro Conditions Narrative</div>
  {signals.overall_summary}
</div>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  § 2 — RBI LIQUIDITY & INR STRESS
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown(
    "<div class='section-header'>§ 02 — RBI Liquidity &amp; INR Stress</div>",
    unsafe_allow_html=True,
)

# ── RBI Liquidity ──────────────────────────────────────────────────────────────
st.markdown("<div class='section-header-sm'>RBI Liquidity Operations</div>", unsafe_allow_html=True)

injection_keys = ["repo", "vrr", "omo_purchase"]
absorption_keys = ["reverse_repo", "vrrr", "sdf", "omo_sale"]

injection_df = pd.DataFrame({
    "Operation": [rbi["labels"].get(k, k) for k in injection_keys],
    "Value":     [rbi["operations"].get(k, 0) for k in injection_keys],
})
absorption_df = pd.DataFrame({
    "Operation": [rbi["labels"].get(k, k) for k in absorption_keys],
    "Value":     [rbi["operations"].get(k, 0) for k in absorption_keys],
})
injection_df  = injection_df[injection_df["Value"] > 0]
absorption_df = absorption_df[absorption_df["Value"] > 0]

rib1, rib2 = st.columns([1.1, 1.3])

with rib1:
    st.plotly_chart(
        chart_rbi_liquidity_corridor(injection_df, absorption_df),
        use_container_width=True,
        config={"displayModeBar": False},
    )

with rib2:
    st.plotly_chart(
        chart_net_liquidity_trend(rbi_hist),
        use_container_width=True,
        config={"displayModeBar": False},
    )
    st.markdown(f"""
    <div class='signal-box'>
      <div class='signal-label'>Liquidity Interpretation</div>
      {liq.interpretation}
    </div>
    """, unsafe_allow_html=True)

# ── INR Stress ─────────────────────────────────────────────────────────────────
st.markdown("<div class='section-header-sm'>INR Stress Analysis</div>", unsafe_allow_html=True)

inr1, inr2, inr3 = st.columns([1, 1, 1])

with inr1:
    st.plotly_chart(
        chart_inr_component_radar(inr.component_scores),
        use_container_width=True,
        config={"displayModeBar": False},
    )

with inr2:
    st.plotly_chart(
        chart_usdinr(hist),
        use_container_width=True,
        config={"displayModeBar": False},
    )
    st.plotly_chart(
        chart_brent(hist),
        use_container_width=True,
        config={"displayModeBar": False},
    )

with inr3:
    st.markdown(f"""
    <div class='signal-box'>
      <div class='signal-label'>INR Regime</div>
      <span style='font-family: IBM Plex Mono, monospace; font-size: 16px;
                   font-weight: 600; color: {inr.color};'>{inr.regime}</span>
    </div>
    """, unsafe_allow_html=True)
    st.markdown(f"""
    <div class='signal-box'>
      <div class='signal-label'>Stress Assessment</div>
      {inr.interpretation}
    </div>
    """, unsafe_allow_html=True)

    # Component mini bars
    st.markdown("<div class='signal-label' style='margin-top:10px;'>Component Scores</div>", unsafe_allow_html=True)
    comp_labels = {"dxy": "DXY", "brent": "Oil", "usdinr": "INR Level", "yield": "Yield"}
    for k, v in inr.component_scores.items():
        bar_pct = int(v)
        bar_color = "#00e5a0" if v < 40 else ("#f0c040" if v < 65 else "#ff7b5e")
        st.markdown(f"""
        <div style='font-family: IBM Plex Mono, monospace; font-size: 10px;
                    color: #7a96b0; margin-bottom: 3px;'>
          {comp_labels.get(k, k)} <span style='color:{bar_color}; font-weight:600;'>{v:.0f}</span>
          <div style='background:#1e2a3a; border-radius:2px; height:4px; margin-top:2px;'>
            <div style='background:{bar_color}; width:{bar_pct}%; height:4px; border-radius:2px;'></div>
          </div>
        </div>
        """, unsafe_allow_html=True)

with st.expander("Understanding INR Stress Score"):
    st.markdown("""
### INR Stress Score
Composite indicator measuring macro pressure on the Indian Rupee.

Built using:
- DXY (global dollar strength)
- Brent crude oil
- USDINR
- India 10Y bond yield

| Score Range | Meaning |
|---|---|
| 0–30  | Stable INR environment |
| 30–50 | Mild pressure |
| 50–70 | Elevated stress |
| 70–85 | High INR vulnerability |
| 85+   | Severe external pressure |
""")


# ═══════════════════════════════════════════════════════════════════════════════
#  § 3 — INSTITUTIONAL FLOWS & FOREX
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown(
    "<div class='section-header'>§ 03 — Institutional Flows &amp; Forex Reserves</div>",
    unsafe_allow_html=True,
)

# ── Institutional Flow Tracker ─────────────────────────────────────────────────
st.markdown("<div class='section-header-sm'>FII / DII Flow Tracker</div>", unsafe_allow_html=True)

fi1, fi2, fi3, fi4 = st.columns(4)
with fi1:
    st.metric("FII Equity Flow", f"₹{fii_data.daily_fii_equity:,.0f} Cr")
with fi2:
    st.metric("DII Equity Flow", f"₹{fii_data.daily_dii_equity:,.0f} Cr")
with fi3:
    st.metric("Market Absorption", f"₹{fii_data.market_absorption:,.0f} Cr",
              delta=f"FII: ₹{fii_data.net_fii:,.0f} Cr")
with fi4:
    st.metric("Macro Pressure", f"{fii_data.macro_pressure_score:.0f}/100",
              delta=f"Flow Score: {fii_data.flow_score:.0f}")

fi5, fi6 = st.columns(2)
with fi5:
    st.metric("30D Cumulative Net Flow", f"₹{fii_data.cumulative_30d_net:,.0f} Cr")
with fi6:
    st.metric("5D Rolling Average", f"₹{fii_data.rolling_avg_5d:,.0f} Cr")

st.markdown(f"""
<div class='signal-box'>
  <div class='signal-label'>Institutional Flow Regime</div>
  <span style='color:{fii_data.regime_color}; font-weight:600; font-family:IBM Plex Mono, monospace;'>{fii_data.flow_regime}</span>
  <div style='margin-top:8px; line-height:1.8;'>{fii_data.interpretation}</div>
</div>
""", unsafe_allow_html=True)

with st.expander("View Institutional Flow History & Understanding"):
    st.dataframe(fii_data.history, use_container_width=True)

# ── Forex Reserve Monitor ─────────────────────────────────────────────────────
st.markdown("<div class='section-header-sm'>Forex Reserve Monitor</div>", unsafe_allow_html=True)

fx1, fx2, fx3, fx4 = st.columns(4)
with fx1:
    st.metric("Forex Reserves", f"${forex_data.current_reserves:,.0f} Bn")
with fx2:
    st.metric("Import Cover", f"{forex_data.import_cover_months:.1f} Months")
with fx3:
    st.metric("Reserve Score", f"{forex_data.reserve_score:.0f}/100")
with fx4:
    st.metric("INR Defense", forex_data.inr_defense_strength.split("—")[0].strip())

st.markdown(f"""
<div class='signal-box'>
  <div class='signal-label'>Reserve Adequacy Regime</div>
  <span style='color:{forex_data.adequacy_color}; font-weight:600; font-family:IBM Plex Mono, monospace;'>{forex_data.adequacy_regime}</span>
  <div style='margin-top:8px; line-height:1.8;'>
    RBI intervention capacity estimated at approximately ${forex_data.intervention_capacity:,.0f} Bn. {forex_data.inr_defense_strength}
  </div>
</div>
""", unsafe_allow_html=True)

fx5, fx6, fx7 = st.columns(3)
with fx5:
    st.metric("WoW Change", f"{forex_data.change_wow:+.1f} Bn")
with fx6:
    st.metric("MoM Change", f"{forex_data.change_mom:+.1f} Bn")
with fx7:
    st.metric("Peak Drawdown", f"{forex_data.peak_drawdown_pct:.1f}%")

with st.expander("View Forex Reserve History"):
    st.dataframe(forex_data.history, use_container_width=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  § 4 — FIXED INCOME & G-SEC
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown(
    "<div class='section-header'>§ 04 — Fixed Income &amp; G-Sec Spread</div>",
    unsafe_allow_html=True,
)

gs1, gs2, gs3, gs4 = st.columns(4)
with gs1:
    st.metric("India 10Y", f"{gsec_data.india_10y:.2f}%")
with gs2:
    st.metric("US 10Y", f"{gsec_data.us_10y:.2f}%")
with gs3:
    st.metric("Yield Spread", f"{gsec_data.spread_bps:.0f} bps")
with gs4:
    st.metric("Carry Score", f"{gsec_data.carry_score:.0f}/100")

st.markdown(f"""
<div class='signal-box'>
  <div class='signal-label'>Carry Trade Regime</div>
  <span style='color:{gsec_data.carry_color}; font-weight:600; font-family:IBM Plex Mono, monospace;'>{gsec_data.carry_regime}</span>
  <div style='margin-top:8px; line-height:1.8;'>{gsec_data.interpretation}</div>
</div>
""", unsafe_allow_html=True)

# Short-end spreads + real yield
gs5, gs6 = st.columns(2)

with gs5:
    st.markdown("<div class='info-card'>", unsafe_allow_html=True)
    st.markdown("<div class='signal-label'>Short-End Spreads</div>", unsafe_allow_html=True)
    st.markdown(f"""
    <div class='metric-pair'><span class='label'>India 3M</span><span class='value'>{gsec_data.india_3m:.2f}%</span></div>
    <div class='metric-pair'><span class='label'>US 3M</span><span class='value'>{gsec_data.us_3m:.2f}%</span></div>
    <div class='metric-pair'><span class='label'>Short Spread</span><span class='value'>{gsec_data.short_spread_bps:.0f} bps</span></div>
    <div class='metric-pair'><span class='label'>Bond Stress Score</span><span class='value'>{gsec_data.bond_stress_score:.0f}/100</span></div>
    """, unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

with gs6:
    st.markdown(f"""
    <div class='signal-box' style='min-height: 175px;'>
      <div class='signal-label'>Real Yield Assessment</div>
      India's estimated real 10Y yield (10Y minus CPI):<br><br>
      <span style='font-family: IBM Plex Mono, monospace; font-size: 24px; font-weight: 600; color: {"#00e5a0" if gsec_data.real_yield_india > 0 else "#ff7b5e"};'>
        {gsec_data.real_yield_india:.2f}%
      </span>
    </div>
    """, unsafe_allow_html=True)

with st.expander("Understanding G-Sec & Real Yield Metrics"):
    st.markdown("""
### Carry Score
Measures attractiveness of Indian bonds relative to US yields.

Built using:
- India-US yield spread
- short-end carry spreads
- real yield differentials

Higher carry = improved foreign bond attractiveness, supports INR stability.

### Real Yield
Real Yield = Bond Yield − Inflation

Positive real yields support bond demand, foreign capital inflows, and INR stability.
""")

with st.expander("View G-Sec Spread History"):
    st.dataframe(gsec_data.history, use_container_width=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  § 5 — EQUITY MARKETS & SECTOR ROTATION
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown(
    "<div class='section-header'>§ 05 — Equity Markets &amp; Sector Rotation</div>",
    unsafe_allow_html=True,
)

# ── Equity Charts ─────────────────────────────────────────────────────────────
eq1, eq2 = st.columns(2)
with eq1:
    if "Nifty" in hist.columns:
        nifty_hist = hist[["Nifty"]]
        fig_nifty = chart_nifty(nifty_hist, title="Nifty 50",
                                line_color="#00E5A8", fill_color="rgba(0,229,168,0.12)")
        st.plotly_chart(fig_nifty, use_container_width=True, config={"displayModeBar": False})
with eq2:
    if "BankNifty" in hist.columns:
        bn_hist = hist[["BankNifty"]].copy()
        fig_bn = chart_nifty(bn_hist, title="Bank Nifty",
                             line_color="#4DA3FF", fill_color="rgba(77,163,255,0.12)")
        st.plotly_chart(fig_bn, use_container_width=True, config={"displayModeBar": False})

# ── Sector Heatmap ────────────────────────────────────────────────────────────
st.markdown("<div class='section-header-sm'>Sector Macro Sensitivity</div>", unsafe_allow_html=True)

sh_col1, sh_col2 = st.columns([1.3, 1])

with sh_col1:
    st.plotly_chart(
        sector_heatmap(sector_result.sector_scores, sector_outlook_df=sector_result.sector_outlook),
        use_container_width=True,
        config={"displayModeBar": False},
    )

with sh_col2:
    outlook = sector_result.sector_outlook.copy()
    colors = outlook["Color"].tolist()
    fig_outlook = go.Figure(go.Bar(
        x=outlook["Score"].tolist(),
        y=outlook["Sector"].tolist(),
        orientation="h",
        marker=dict(color=colors, line=dict(color="#ffffff", width=0.5)),
        text=outlook["Macro View"].tolist(),
        textposition="outside",
        textfont=dict(size=9, family=FONT_FAMILY),
        hovertemplate="<b>%{y}</b><br>Score: %{x:.2f}<br>View: %{text}<extra></extra>",
    ))
    fig_outlook.update_layout(
        title=dict(text="Sector Outlook Ranking", font=dict(size=12, color=TEXT_COLOR, family=FONT_FAMILY), x=0.02),
        paper_bgcolor=PAPER_COLOR,
        plot_bgcolor=BG_COLOR,
        font=dict(color=TEXT_COLOR, family=FONT_FAMILY, size=10),
        margin=dict(l=100, r=100, t=50, b=20),
        height=420,
        xaxis=dict(title=dict(text="Score (−2 to +2)", font=dict(size=9, color="#5A738A")),
                   tickfont=dict(color=TEXT_COLOR, size=9), gridcolor=GRID_COLOR,
                   zeroline=True, zerolinecolor="#2a3a4a", range=[-2.5, 2.8]),
        yaxis=dict(tickfont=dict(size=11, color=TEXT_COLOR), gridcolor=GRID_COLOR, autorange="reversed"),
        showlegend=False,
    )
    fig_outlook.add_vline(x=0, line=dict(color="#4a6070", width=1, dash="dot"))
    st.plotly_chart(fig_outlook, use_container_width=True, config={"displayModeBar": False})

# ── Top Picks / Avoid / Narrative ─────────────────────────────────────────────
tp_col1, tp_col2 = st.columns(2)

with tp_col1:
    st.markdown("""
    <div class='info-card'>
      <div class='signal-label'>Top Picks — Overweight</div>
      <div style='display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px;'>
    """, unsafe_allow_html=True)
    for sector in sector_result.top_picks:
        st.markdown(f"""
        <span style='background: rgba(0,229,160,0.12); border: 1px solid #00e5a0;
                     border-radius: 4px; padding: 3px 10px; display: inline-block;
                     font-family: IBM Plex Mono, monospace; font-size: 11px;
                     color: #00e5a0; font-weight: 600;'>▲ {sector}</span>
        """, unsafe_allow_html=True)
    if not sector_result.top_picks:
        st.markdown("<span style='color: #5A738A; font-size: 11px;'>Neutral — no clear overweight signals</span>", unsafe_allow_html=True)
    st.markdown("</div></div>", unsafe_allow_html=True)

with tp_col2:
    st.markdown("""
    <div class='info-card'>
      <div class='signal-label'>Avoid — Underweight</div>
      <div style='display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px;'>
    """, unsafe_allow_html=True)
    for sector in sector_result.avoid_list:
        st.markdown(f"""
        <span style='background: rgba(255,43,43,0.12); border: 1px solid #ff2b2b;
                     border-radius: 4px; padding: 3px 10px; display: inline-block;
                     font-family: IBM Plex Mono, monospace; font-size: 11px;
                     color: #ff7b5e; font-weight: 600;'>▼ {sector}</span>
        """, unsafe_allow_html=True)
    if not sector_result.avoid_list:
        st.markdown("<span style='color: #5A738A; font-size: 11px;'>Neutral — no clear underweight signals</span>", unsafe_allow_html=True)
    st.markdown("</div></div>", unsafe_allow_html=True)

st.markdown(f"""
<div class='signal-box'>
  <div class='signal-label'>Sector Rotation Narrative</div>
  {sector_result.narrative}
</div>
""", unsafe_allow_html=True)

with st.expander("Understanding the Sector Sensitivity Matrix"):
    st.markdown("""
### Sector Macro Sensitivity Matrix

Shows how each sector is structurally exposed to five key macro factors.

**Sensitivity Scale (−2 to +2):**
- **+2** — Strongly benefits from this factor
- **+1** — Moderately benefits
- **0** — Neutral
- **−1** — Moderately harmed
- **−2** — Strongly harmed

**Outlook Score** is the weighted dot product of sector sensitivities and current macro environment direction.
""")


# ═══════════════════════════════════════════════════════════════════════════════
#  § 6 — RETAIL IMPACT SIMULATOR
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown(
    "<div class='section-header'>§ 06 — Retail Impact Simulator</div>",
    unsafe_allow_html=True,
)

retail = calculate_retail_impact(
    loan_amount         = float(loan_amount),
    sip_amount          = float(sip_amount),
    import_exposure_pct = float(import_exposure),
    liquidity_score     = liq.score,
    inr_stress_score    = inr.score,
)

ri1, ri2, ri3, ri4 = st.columns(4)

emi_color = "#ff7b5e" if retail.emi_change_abs > 0 else "#00e5a0"
with ri1:
    st.metric("EMI Impact (Monthly)", f"₹{abs(retail.emi_change_abs):,.0f}",
              delta=f"{'↑ Rise' if retail.emi_change_abs > 0 else '↓ Relief'} | {retail.emi_change_pct:+.2f}%",
              delta_color="inverse")
with ri2:
    st.metric("Inflation Sensitivity", retail.inflation_sensitivity,
              delta=f"+{retail.inflation_basis_pts:.0f}bps vs baseline",
              delta_color="inverse")
with ri3:
    st.metric("Purchasing Power Impact", f"−{retail.purchasing_power_impact:.2f}%",
              delta="Annualised erosion", delta_color="off")
with ri4:
    st.metric("Import Cost Delta", f"+{retail.import_cost_delta_pct:.1f}%",
              delta="From INR depreciation", delta_color="inverse")

st.markdown(f"""
<div class='signal-box'>
  <div class='signal-label'>Retail Transmission Narrative</div>
  {retail.narrative}
</div>
<div class='signal-box'>
  <div class='signal-label'>SIP / Equity Liquidity Outlook</div>
  {retail.sip_liquidity_benefit}
</div>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  § 7 — MACRO SIGNALS & OUTLOOK
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown(
    "<div class='section-header'>§ 07 — Macro Signals &amp; Outlook</div>",
    unsafe_allow_html=True,
)

# ── Prediction probabilities bar ──────────────────────────────────────────────
predictions = [
    ("INR Pressure",       pred.inr_pressure_prob,       pred.inr_pressure_level,       "#ff7b5e"),
    ("Banking Strength",   pred.banking_strength_prob,   pred.banking_strength_level,   "#00e5a0"),
    ("Liquidity Squeeze",  pred.liquidity_squeeze_prob,  pred.liquidity_squeeze_level,  "#f0c040"),
    ("Rate Hike Risk",     pred.rate_hike_prob,          pred.rate_hike_level,          "#ff2b2b"),
]

# Probability gauge bars
for label, prob, level, color in predictions:
    st.markdown(f"""
    <div style='margin-bottom: 6px;'>
      <div style='display: flex; justify-content: space-between; font-family: IBM Plex Mono, monospace; font-size: 11px; color: #7a96b0; margin-bottom: 2px;'>
        <span>{label}</span>
        <span style='color: {color}; font-weight: 600;'>{prob:.0f}% — {level}</span>
      </div>
      <div style='background: #1e2a3a; border-radius: 3px; height: 6px; overflow: hidden;'>
        <div style='background: {color}; width: {prob}%; height: 6px; border-radius: 3px;'></div>
      </div>
    </div>
    """, unsafe_allow_html=True)

st.markdown(f"""
<div class='signal-box' style='margin-top: 12px;'>
  <div class='signal-label'>30-Day Macro Regime Forecast</div>
  <span style='color: {"#00e5a0" if "Risk-On" in pred.macro_regime_30d else "#f0c040" if "Neutral" in pred.macro_regime_30d else "#ff7b5e"};
               font-weight: 600; font-size: 14px;'>{pred.macro_regime_30d}</span>
  &nbsp;<span style='color: #5A738A; font-size: 11px;'>(Confidence: {pred.regime_confidence})</span>
</div>
""", unsafe_allow_html=True)

# ── Action Watch / Catalysts ──────────────────────────────────────────────────
st.markdown("<div class='section-header-sm'>Action Watch / Catalysts</div>", unsafe_allow_html=True)
for item in signals.action_watch + pred.outlook_bullets:
    st.markdown(f"""
    <div style='font-family: IBM Plex Mono, monospace; font-size: 11px;
                color: #c8d6e8; padding: 4px 0 4px 14px;
                border-left: 2px solid #1e2a3a; margin-bottom: 4px;'>
      ◆ {item}
    </div>
    """, unsafe_allow_html=True)

# ── Signal Boxes ──────────────────────────────────────────────────────────────
st.markdown("<div class='section-header-sm'>Macro Outlook Signals</div>", unsafe_allow_html=True)

sig1, sig2, sig3 = st.columns(3)
with sig1:
    st.markdown(f"""
    <div class='signal-box'>
      <div class='signal-label'>📈 Equity Outlook</div>
      {signals.equity_outlook}
    </div>
    """, unsafe_allow_html=True)
with sig2:
    st.markdown(f"""
    <div class='signal-box'>
      <div class='signal-label'>💱 INR Outlook</div>
      {signals.inr_outlook}
    </div>
    """, unsafe_allow_html=True)
with sig3:
    st.markdown(f"""
    <div class='signal-box'>
      <div class='signal-label'>🏛 Bond Market</div>
      {signals.bond_outlook}
    </div>
    """, unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  FOOTER
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown("<hr>", unsafe_allow_html=True)

st.markdown("""
<div style='text-align:center; font-family:IBM Plex Mono, monospace; font-size:10px;
            color:#5A738A; padding-top:8px; padding-bottom:20px; line-height:1.8;'>
INDIA MACRO PULSE · INSTITUTIONAL LIQUIDITY &amp; FX MONITORING ENGINE<br>
Research Prototype · Macro Systems Architecture · Treasury &amp; Market Analytics<br>
Data Sources: yfinance · Statistical Releases of RBI Liquidity Operations · Internal Macro Models
</div>
""", unsafe_allow_html=True)
