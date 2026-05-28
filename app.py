"""
app.py
------
India Macro Pulse Dashboard
Institutional Liquidity & INR Monitoring Engine

Run with:  streamlit run app.py

Architecture:
  market_data   → live prices & history
  rbi_data      → mock RBI operations
  liquidity_engine → net liquidity + regime
  inr_stress    → INR composite stress score
  retail_impact → EMI / inflation / purchasing power
  signals       → macro commentary
  charts        → Plotly visualisations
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
from modules.market_data    import get_market_data
from modules.rbi_data       import get_rbi_liquidity_data, get_rbi_liquidity_history
from modules.liquidity_engine import analyse_liquidity
from modules.inr_stress     import calculate_inr_stress
from modules.retail_impact  import calculate_retail_impact
from modules.signals        import generate_signals
from modules.charts         import (
    chart_usdinr, chart_dxy, chart_brent, chart_nifty,
    chart_liquidity_score, chart_inr_stress_score,
    chart_rbi_liquidity_corridor, chart_net_liquidity_trend,     
    chart_yearly_liquidity_overview,
    chart_inr_component_radar,
)
from modules.fii_dii import get_fii_dii_data

from modules.forex_reserves import (
    get_forex_reserve_data
)

from modules.gsec_engine import (
    get_gsec_data
)

from modules.sector_model import (
    sector_sensitivity_model
)

from modules.prediction_engine import (
    generate_predictions
)

from modules.liquidity_squeeze import (
    liquidity_squeeze_probability
)

from modules.heatmaps import (
    sector_heatmap,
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
    font-size: 18px;
    font-weight: 600;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    color: #F4F7FB;
    border-bottom: 1px solid #1C2735;
    padding-bottom: 10px;
    margin-top: 30px;
    margin-bottom: 18px;
}

/* ============================================
   DASHBOARD TITLE
============================================ */

.dash-title {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 38px;
    font-weight: 700;
    color: #F4F7FB;
    letter-spacing: -0.02em;
}

.dash-subtitle {
    font-size: 13px;
    color: #7A96B0;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    margin-top: -4px;
}

/* ============================================
   METRIC CARDS
============================================ */

[data-testid="stMetric"] {
    background: linear-gradient(180deg, #0C121A 0%, #0A0F16 100%);
    border: 1px solid #182433;
    border-radius: 10px;
    padding: 16px;
    min-height: 120px;
    box-shadow: 0 0 0 1px rgba(255,255,255,0.02);
}

[data-testid="stMetricLabel"] {
    color: #7A96B0 !important;
    font-size: 14px !important;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    font-family: 'IBM Plex Mono', monospace;
    font-weight: 500;
}

[data-testid="stMetricValue"] {
    color: #F4F7FB !important;
    font-size: 14px !important;
    font-family: 'IBM Plex Mono', monospace !important;
    font-weight: 600;
}

[data-testid="stMetricDelta"] {
    font-size: 11px !important;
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
    padding: 16px;
    margin-bottom: 12px;
    line-height: 1.7;
    font-size: 13px;
}

.signal-label {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 10px;
    color: #7A96B0;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    margin-bottom: 6px;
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
    margin-top: 22px;
    margin-bottom: 22px;
}

/* ============================================
   SCROLLBAR
============================================ */

::-webkit-scrollbar {
    width: 6px;
    height: 6px;
}

::-webkit-scrollbar-track {
    background: #0A0F16;
}

::-webkit-scrollbar-thumb {
    background: #1F2C3D;
    border-radius: 3px;
}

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
        min_value=0,
        max_value=10_000_000,
        value=2_500_000,
        step=100_000,
        help="Your total outstanding home/auto/personal loan principal.",
    )
    sip_amount = st.number_input(
        "Monthly SIP (₹)",
        min_value=0,
        max_value=500_000,
        value=10_000,
        step=1_000,
        help="Your monthly SIP investment amount.",
    )
    import_exposure = st.slider(
        "Import Exposure (% of spend)",
        min_value=0,
        max_value=80,
        value=20,
        step=5,
        help="Estimate what % of your monthly expenditure is on imported goods (electronics, fuel, etc.).",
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
#  DATA LOADING  (cached for 5 minutes)
# ═══════════════════════════════════════════════════════════════════════════════
@st.cache_data(ttl=300, show_spinner=False)
def load_all_data():

    latest, hist = get_market_data()
    rbi           = get_rbi_liquidity_data()
    rbi_hist      = get_rbi_liquidity_history(30)
    liquidity_res = analyse_liquidity(rbi["operations"])
    inr_res       = calculate_inr_stress(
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
    fii_data = get_fii_dii_data()

    forex_data = get_forex_reserve_data()

    gsec_data = get_gsec_data()

    return {
    "latest": latest,
    "hist": hist,
    "rbi": rbi,
    "rbi_hist": rbi_hist,
    "liq": liquidity_res,
    "inr": inr_res,
    "signals": signals,
    "fii_data": fii_data,
    "forex_data": forex_data,
    "gsec_data": gsec_data,
}
with st.spinner("Loading macro data…"):

    data = load_all_data()

    latest = data["latest"]

    hist = data["hist"]

    rbi = data["rbi"]

    rbi_hist = data["rbi_hist"]

    liq = data["liq"]

    inr = data["inr"]

    signals = data["signals"]

    fii_data = data["fii_data"]

    forex_data = data["forex_data"]

    gsec_data = data["gsec_data"]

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
            margin-top: 4px; margin-bottom: 16px;'>
  As of {rbi["as_of"]} &nbsp;|&nbsp; {signals.risk_flag}
</div>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  TOP KPI ROW
# ═══════════════════════════════════════════════════════════════════════════════
k1, k2, k3, k4, k5, k6 = st.columns(6)

net_liq_cr = rbi.get("net_liquidity", 0)
with k1:
    st.metric(
        "Net Liquidity",
        f"₹{net_liq_cr/1000:,.1f}K Cr",
        delta=f"{'Surplus' if net_liq_cr > 0 else 'Deficit'}",
    )
with k2:
    st.metric("Liquidity Regime", liq.regime)
with k3:
    st.metric("INR Stress Score", f"{inr.score}/100", delta=inr.regime)
with k4:
    st.metric("USD/INR", f"₹{latest.get('USDINR', 84.3):.2f}")
with k5:
    st.metric("Brent Crude", f"${latest.get('Brent', 85.2):.1f}")
with k6:
    st.metric("DXY", f"{latest.get('DXY', 104.5):.2f}")


st.markdown("<hr>", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 1 — RBI LIQUIDITY MONITOR
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown("<div class='section-header'>§ 01 — RBI Liquidity Monitor</div>", unsafe_allow_html=True)

col_ops, col_trend = st.columns([1, 1.3])

    # Data table
   # =============================================================================
# RBI LIQUIDITY SPLIT
# =============================================================================

injection_keys = [
    "repo",
    "vrr",
    "omo_purchase",
]

absorption_keys = [
    "reverse_repo",
    "vrrr",
    "sdf",
    "omo_sale",
]

# -------------------------------------------------------------------------
# INJECTION DF
# -------------------------------------------------------------------------

injection_df = pd.DataFrame({

    "Operation": [
        rbi["labels"].get(k, k)
        for k in injection_keys
    ],

    "Value": [
        rbi["operations"].get(k, 0)
        for k in injection_keys
    ],

})

# -------------------------------------------------------------------------
# ABSORPTION DF
# -------------------------------------------------------------------------

absorption_df = pd.DataFrame({

    "Operation": [
        rbi["labels"].get(k, k)
        for k in absorption_keys
    ],

    "Value": [
        rbi["operations"].get(k, 0)
        for k in absorption_keys
    ],

})

# -------------------------------------------------------------------------
# REMOVE ZERO VALUES
# -------------------------------------------------------------------------

injection_df = injection_df[
    injection_df["Value"] > 0
]

absorption_df = absorption_df[
    absorption_df["Value"] > 0
]
# =============================================================================
# CHART
# =============================================================================

with col_ops:

    st.plotly_chart(

        chart_rbi_liquidity_corridor(

            injection_df,

            absorption_df

        ),

        use_container_width=True

    )

with col_trend:
    st.plotly_chart(
        chart_net_liquidity_trend(rbi_hist),
        use_container_width=True,
    )
    st.markdown(f"""
    <div class='signal-box'>
      <div class='signal-label'>Liquidity Interpretation</div>
      {liq.interpretation}
    </div>
    """, unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 2 — INR STRESS DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown("<div class='section-header'>§ 02 — INR Stress Engine</div>", unsafe_allow_html=True)

col_inr1, col_inr2, col_inr3 = st.columns([1.2, 1.2, 1])

with col_inr1:
    st.plotly_chart(chart_usdinr(hist), use_container_width=True)
    st.plotly_chart(chart_brent(hist),  use_container_width=True)

with col_inr2:
    st.plotly_chart(chart_dxy(hist), use_container_width=True)
    st.plotly_chart(chart_inr_component_radar(inr.component_scores), use_container_width=True)

with col_inr3:
    st.plotly_chart(chart_inr_stress_score(inr.score), use_container_width=True)

    st.markdown(f"""
    <div class='signal-box' style='margin-top:10px;'>
      <div class='signal-label'>INR Regime</div>
      <span style='font-family: IBM Plex Mono, monospace; font-size: 14px;
                   font-weight: 600; color: {inr.color};'>{inr.regime}</span>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(f"""
    <div class='signal-box'>
      <div class='signal-label'>Stress Assessment</div>
      {inr.interpretation}
    </div>
    """, unsafe_allow_html=True)

    # Component scores
    st.markdown("""<div class='signal-label' style='margin-top:12px;'>Component Scores</div>""", unsafe_allow_html=True)
    comp_labels = {"dxy": "DXY Pressure", "brent": "Oil Pressure", "usdinr": "INR Level", "yield": "Yield Stress"}
    for k, v in inr.component_scores.items():
        bar_pct = int(v)
        bar_color = "#00e5a0" if v < 40 else ("#f0c040" if v < 65 else "#ff7b5e")
        st.markdown(f"""
        <div style='font-family: IBM Plex Mono, monospace; font-size: 10px;
                    color: #7a96b0; margin-bottom: 4px;'>
          {comp_labels.get(k,k)} &nbsp;
          <span style='color:{bar_color}; font-weight:600;'>{v:.0f}</span>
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

---

### Interpretation

| Score Range | Meaning |
|---|---|
|  0–30 | Stable INR environment |
| 30–50 | Mild pressure |
| 50–70 | Elevated stress |
| 70–85 | High INR vulnerability |
| 85+ | Severe external pressure |

Higher scores imply:
- stronger dollar pressure
- imported inflation risk
- tighter financial conditions

""")
# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 3 — LIQUIDITY REGIME
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown("<div class='section-header'>§ 03 — Liquidity Regime Classifier</div>", unsafe_allow_html=True)

col_lq1, col_lq2, col_lq3 = st.columns([1, 1, 2])

with col_lq1:
    st.plotly_chart(chart_liquidity_score(liq.score), use_container_width=True)

with col_lq2:
    nifty_price = latest.get("Nifty", 22350)
    banknifty_price = latest.get("BankNifty", 47800)
    st.metric("Nifty 50", f"{nifty_price:,.0f}")
    st.metric("Bank Nifty", f"{banknifty_price:,.0f}")
    st.metric("India 10Y Yield", f"{latest.get('India10Y', 7.18):.2f}%")

with col_lq3:
    # Regime scale visual
    regimes = [
        ("Severe Deficit",  "#ff2b2b", liq.regime == "Severe Deficit"),
        ("Deficit",         "#ff7b5e", liq.regime == "Deficit"),
        ("Neutral",         "#f0c040", liq.regime == "Neutral"),
        ("Moderate Surplus","#4dd9ac", liq.regime == "Moderate Surplus"),
        ("Excess Liquidity","#00e5a0", liq.regime == "Excess Liquidity"),
    ]
    st.markdown("""<div class='signal-label'>Regime Scale</div>""", unsafe_allow_html=True)
    for label, color, active in regimes:
        border = f"2px solid {color}" if active else "1px solid #1e2a3a"
        bg = f"rgba({int(color[1:3],16)},{int(color[3:5],16)},{int(color[5:7],16)},0.15)" if active else "#0f1623"
        st.markdown(f"""
        <div style='border: {border}; background: {bg}; border-radius: 4px;
                    padding: 8px 14px; margin-bottom: 6px;
                    font-family: IBM Plex Mono, monospace; font-size: 12px;
                    color: {color if active else "#4a6070"};
                    font-weight: {"600" if active else "400"};'>
          {'▶ ' if active else '  '}{label}{"  ← Current" if active else ""}
        </div>
        """, unsafe_allow_html=True)
with st.expander("Understanding Liquidity Regimes"):

    st.markdown("""

### Liquidity Score
Measures overall banking-system liquidity conditions.

Built using:
- RBI liquidity operations
- liquidity injections/withdrawals
- system funding conditions

---

### Regime Meaning

| Regime | Interpretation |
|---|---|
| Excess Liquidity | Highly accommodative |
| Moderate Surplus | Supportive liquidity |
| Neutral | Balanced conditions |
| Deficit | Tightening liquidity |
| Severe Deficit | System stress conditions |

Liquidity strongly impacts:
- bond yields
- lending conditions
- market risk appetite

""")

# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 4 — RETAIL IMPACT SIMULATOR
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown("<div class='section-header'>§ 04 — Retail Impact Simulator</div>", unsafe_allow_html=True)

retail = calculate_retail_impact(
    loan_amount         = float(loan_amount),
    sip_amount          = float(sip_amount),
    import_exposure_pct = float(import_exposure),
    liquidity_score     = liq.score,
    inr_stress_score    = inr.score,
)

r1, r2, r3, r4 = st.columns(4)

emi_color = "#ff7b5e" if retail.emi_change_abs > 0 else "#00e5a0"
with r1:
    st.metric(
        "EMI Impact (Monthly)",
        f"₹{abs(retail.emi_change_abs):,.0f}",
        delta=f"{'↑ Rise' if retail.emi_change_abs > 0 else '↓ Relief'} | {retail.emi_change_pct:+.2f}%",
        delta_color="inverse",
    )
with r2:
    st.metric(
        "Inflation Sensitivity",
        retail.inflation_sensitivity,
        delta=f"+{retail.inflation_basis_pts:.0f}bps vs baseline",
        delta_color="inverse",
    )
with r3:
    st.metric(
        "Purchasing Power Impact",
        f"−{retail.purchasing_power_impact:.2f}%",
        delta="Annualised erosion",
        delta_color="off",
    )
with r4:
    st.metric(
        "Import Cost Delta",
        f"+{retail.import_cost_delta_pct:.1f}%",
        delta="From INR depreciation",
        delta_color="inverse",
    )

st.markdown(f"""
<div class='signal-box' style='margin-top:12px;'>
  <div class='signal-label'>Retail Transmission Narrative</div>
  {retail.narrative}
</div>
""", unsafe_allow_html=True)

st.markdown(f"""
<div class='signal-box'>
  <div class='signal-label'>SIP / Equity Liquidity Outlook</div>
  {retail.sip_liquidity_benefit}
</div>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 5 — MACRO SIGNAL GENERATOR
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown("<div class='section-header'>§ 05 — Macro Signal Generator</div>", unsafe_allow_html=True)

sig_col1, sig_col2, sig_col3 = st.columns(3)

with sig_col1:
    st.markdown(f"""
    <div class='signal-box'>
      <div class='signal-label'>📈 Equity Outlook</div>
      {signals.equity_outlook}
    </div>
    """, unsafe_allow_html=True)

with sig_col2:
    st.markdown(f"""
    <div class='signal-box'>
      <div class='signal-label'>💱 INR Outlook</div>
      {signals.inr_outlook}
    </div>
    """, unsafe_allow_html=True)

with sig_col3:
    st.markdown(f"""
    <div class='signal-box'>
      <div class='signal-label'>🏛 Bond Market</div>
      {signals.bond_outlook}
    </div>
    """, unsafe_allow_html=True)

# Action watch list
st.markdown("""<div class='signal-label' style='margin-top:20px;'>Action Watch / Catalysts</div>""", unsafe_allow_html=True)
for item in signals.action_watch:
    st.markdown(f"""
    <div style='font-family: IBM Plex Mono, monospace; font-size: 12px;
                color: #c8d6e8; padding: 6px 0 6px 14px;
                border-left: 2px solid #1e2a3a; margin-bottom: 6px;'>
      ◆ {item}
    </div>
    """, unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 6 — EQUITY MARKET SNAPSHOT
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown(
    "<div class='section-header'>§ 06 — Equity Market Snapshot</div>",
    unsafe_allow_html=True
)

eq1, eq2 = st.columns(2)

# =====================================================
# NIFTY 50
# =====================================================

with eq1:

    if "Nifty" in hist.columns:

        nifty_hist = hist[["Nifty"]]

        fig_nifty = chart_nifty(
            nifty_hist,
            title="Nifty 50",
            line_color="#00E5A8",
            fill_color="rgba(0,229,168,0.12)"
        )

        st.plotly_chart(
            fig_nifty,
            use_container_width=True
        )

# =====================================================
# BANK NIFTY
# =====================================================

with eq2:

    if "BankNifty" in hist.columns:

        bn_hist = hist[["BankNifty"]].copy()

        fig_bn = chart_nifty(
            bn_hist,
            title="Bank Nifty",
            line_color="#4DA3FF",
            fill_color="rgba(77,163,255,0.12)"
        )

        st.plotly_chart(
            fig_bn,
            use_container_width=True
        )


# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 07 — INSTITUTIONAL FLOW TRACKER
# ═══════════════════════════════════════════════════════════════════════════════

st.markdown(
    "<div class='section-header'>§ 07 — Institutional Flow Tracker</div>",
    unsafe_allow_html=True
)

f1, f2, f3, f4 = st.columns(4)

# =====================================================
# FII FLOW
# =====================================================

with f1:

    st.metric(
        "FII Equity Flow",
        f"₹{fii_data.daily_fii_equity:,.0f} Cr"
    )

# =====================================================
# DII FLOW
# =====================================================

with f2:

    st.metric(
        "DII Equity Flow",
        f"₹{fii_data.daily_dii_equity:,.0f} Cr"
    )

# =====================================================
# NET FLOW
# =====================================================

with f3:

    st.metric(
        "Market Absorption",
        f"₹{fii_data.market_absorption:,.0f} Cr",
        delta=f"FII: ₹{fii_data.net_fii:,.0f} Cr"
    )

# =====================================================
# FLOW SCORE
# =====================================================

with f4:

    st.metric(
        "Macro Pressure",
        f"{fii_data.macro_pressure_score:.0f}/100",
        delta=f"Flow Score: {fii_data.flow_score:.0f}"
    )

# =====================================================
# FLOW REGIME
# =====================================================

st.markdown(
    f"""
    <div class='signal-box'>
      <div class='signal-label'>Institutional Flow Regime</div>

      <span style='color:{fii_data.regime_color};
                   font-weight:600;
                   font-family:IBM Plex Mono, monospace;'>

        {fii_data.flow_regime}

      </span>

      <div style='margin-top:10px; line-height:1.8;'>
        {fii_data.interpretation}
      </div>

    </div>
    """,
    unsafe_allow_html=True
)

# =====================================================
# FLOW STATISTICS
# =====================================================

s1, s2 = st.columns(2)

with s1:

    st.metric(
        "30D Cumulative Net Flow",
        f"₹{fii_data.cumulative_30d_net:,.0f} Cr"
    )

with s2:

    st.metric(
        "5D Rolling Average",
        f"₹{fii_data.rolling_avg_5d:,.0f} Cr"
    )

# =====================================================
# FLOW HISTORY TABLE
# =====================================================
with st.expander("Understanding Institutional Flow Metrics"):

    st.markdown("""

### Market Absorption
Measures how effectively domestic and foreign institutional flows together are supporting market liquidity.

**Calculation**
- Net FII Flows
- Plus Net DII Flows

Higher positive absorption suggests stronger buying capacity in the market.

---

### Macro Pressure Score
Measures external institutional pressure on Indian markets.

Primarily driven by:
- FII equity flows
- FII debt flows
- Short-term institutional positioning

Higher score:
- supportive foreign participation
- lower external stress

Lower score:
- rising foreign selling pressure
- elevated INR vulnerability

---

### Flow Regimes

| Regime | Meaning |
|---|---|
| Strong Risk-On | Broad institutional buying |
| Risk-On | Stable supportive positioning |
| Neutral | Mixed flow environment |
| Defensive Absorption | DII buying offsetting FII selling |
| Risk-Off | Institutional selling pressure |
| Severe Outflows | Acute external stress |

""")
    
with st.expander("View Institutional Flow History"):

    st.dataframe(
        fii_data.history,
        use_container_width=True
    )

# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 08 — FOREX RESERVE MONITOR
# ═══════════════════════════════════════════════════════════════════════════════

st.markdown(
    "<div class='section-header'>§ 08 — Forex Reserve Monitor</div>",
    unsafe_allow_html=True
)

fx1, fx2, fx3, fx4 = st.columns(4)

# =====================================================
# CURRENT RESERVES
# =====================================================

with fx1:

    st.metric(
        "Forex Reserves",
        f"${forex_data.current_reserves:,.0f} Bn"
    )

# =====================================================
# IMPORT COVER
# =====================================================

with fx2:

    st.metric(
        "Import Cover",
        f"{forex_data.import_cover_months:.1f} Months"
    )

# =====================================================
# RESERVE SCORE
# =====================================================

with fx3:

    st.metric(
        "Reserve Score",
        f"{forex_data.reserve_score:.0f}/100"
    )

# =====================================================
# INR DEFENSE
# =====================================================

with fx4:

    st.metric(
        "INR Defense",
        forex_data.inr_defense_strength
    )

# =====================================================
# RESERVE REGIME BOX
# =====================================================

st.markdown(
    f"""
    <div class='signal-box'>

      <div class='signal-label'>
        Reserve Adequacy Regime
      </div>

      <span style='color:{forex_data.adequacy_color};
                   font-weight:600;
                   font-family:IBM Plex Mono, monospace;'>

        {forex_data.adequacy_regime}

      </span>

      <div style='margin-top:10px; line-height:1.8;'>

        RBI intervention capacity estimated at
        approximately
        ${forex_data.intervention_capacity:,.0f}Bn.

      </div>

    </div>
    """,
    unsafe_allow_html=True
)

# =====================================================
# RESERVE CHANGE METRICS
# =====================================================

r1, r2, r3 = st.columns(3)

with r1:

    st.metric(
        "YoY Change",
        f"{forex_data.change_wow:+.1f} Bn"
    )

with r2:

    st.metric(
        "MoM Change",
        f"{forex_data.change_mom:+.1f} Bn"
    )

with r3:

    st.metric(
        "Peak Drawdown",
        f"{forex_data.peak_drawdown_pct:.1f}%"
    )

# =====================================================
# HISTORY TABLE
# =====================================================

with st.expander("View Forex Reserve History"):

    st.dataframe(
        forex_data.history,
        use_container_width=True
    )

# # ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 09 — G-SEC SPREAD ENGINE
# ═══════════════════════════════════════════════════════════════════════════════

st.markdown(
    "<div class='section-header'>§ 09 — G-Sec Spread Engine</div>",
    unsafe_allow_html=True
)

g1, g2, g3, g4 = st.columns(4)

# =====================================================
# INDIA 10Y
# =====================================================

with g1:

    st.metric(
        "India 10Y",
        f"{gsec_data.india_10y:.2f}%"
    )

# =====================================================
# US 10Y
# =====================================================

with g2:

    st.metric(
        "US 10Y",
        f"{gsec_data.us_10y:.2f}%"
    )

# =====================================================
# SPREAD
# =====================================================

with g3:

    st.metric(
        "Yield Spread",
        f"{gsec_data.spread_bps:.0f} bps"
    )

# =====================================================
# CARRY SCORE
# =====================================================

with g4:

    st.metric(
        "Carry Score",
        f"{gsec_data.carry_score:.0f}/100"
    )

# =====================================================
# CARRY REGIME
# =====================================================

st.markdown(
    f"""
    <div class='signal-box'>

      <div class='signal-label'>
        Carry Trade Regime
      </div>

      <span style='color:{gsec_data.carry_color};
                   font-weight:600;
                   font-family:IBM Plex Mono, monospace;'>

        {gsec_data.carry_regime}

      </span>

      <div style='margin-top:10px; line-height:1.8;'>

        {gsec_data.interpretation}

      </div>

    </div>
    """,
    unsafe_allow_html=True
)

# =====================================================
# SHORT-END SPREADS
# =====================================================

s1, s2, s3, s4 = st.columns(4)

with s1:

    st.metric(
        "India 3M",
        f"{gsec_data.india_3m:.2f}%"
    )

with s2:

    st.metric(
        "US 3M",
        f"{gsec_data.us_3m:.2f}%"
    )

with s3:

    st.metric(
        "Short Spread",
        f"{gsec_data.short_spread_bps:.0f} bps"
    )

with s4:

    st.metric(
        "Bond Stress",
        f"{gsec_data.bond_stress_score:.0f}/100"
    )

# =====================================================
# REAL YIELD
# =====================================================

st.markdown(
    f"""
    <div class='signal-box'>

      <div class='signal-label'>
        Real Yield Assessment
      </div>

      India's estimated real 10Y yield currently stands at:

      <b>{gsec_data.real_yield_india:.2f}%</b>

    </div>
    """,
    unsafe_allow_html=True
)
with st.expander("Understanding G-Sec & Real Yield Metrics"):

    st.markdown("""

### Carry Score
Measures attractiveness of Indian bonds relative to US yields.

Built using:
- India-US yield spread
- short-end carry spreads
- real yield differentials

Higher carry:
- improves foreign bond attractiveness
- supports INR stability

---

### Real Yield
Real Yield = Bond Yield − Inflation

Represents inflation-adjusted return earned by investors.

Positive real yields generally support:
- bond demand
- foreign capital inflows
- INR stability

""")
# =====================================================
# HISTORY TABLE
# =====================================================

with st.expander("View G-Sec Spread History"):

    st.dataframe(
        gsec_data.history,
        use_container_width=True
    )
# ═══════════════════════════════════════════════════════════════════════════════
#  SECTION 10 — SECTOR MACRO SENSITIVITY HEATMAP
# ═══════════════════════════════════════════════════════════════════════════════

st.markdown(
    "<div class='section-header'>§ 10 — Sector Macro Sensitivity Heatmap</div>",
    unsafe_allow_html=True
)

# Compute sector analysis from current macro inputs
sector_result = sector_sensitivity_model(
    liquidity_score=liq.score,
    brent=latest.get("Brent", 85.0),
    inr_stress=inr.score,
    india_10y=latest.get("India10Y", 7.18),
    rate_hike_prob=30.0,
)

sh1, sh2 = st.columns([1.3, 1])

with sh1:
    st.plotly_chart(
        sector_heatmap(
            sector_result.sector_scores,
            sector_outlook_df=sector_result.sector_outlook,
        ),
        use_container_width=True,
    )

with sh2:
    # Sector outlook bar chart
    outlook = sector_result.sector_outlook.copy()
    colors = outlook["Color"].tolist()

    fig_outlook = go.Figure(go.Bar(
        x=outlook["Score"].tolist(),
        y=outlook["Sector"].tolist(),
        orientation="h",
        marker=dict(
            color=colors,
            line=dict(color="#ffffff", width=0.5),
        ),
        text=outlook["Macro View"].tolist(),
        textposition="outside",
        textfont=dict(size=9, family=FONT_FAMILY),
        hovertemplate="<b>%{y}</b><br>Score: %{x:.2f}<br>View: %{text}<extra></extra>",
    ))
    fig_outlook.update_layout(
        title=dict(
            text="Sector Outlook Ranking",
            font=dict(size=12, color=TEXT_COLOR, family=FONT_FAMILY),
            x=0.02,
        ),
        paper_bgcolor=PAPER_COLOR,
        plot_bgcolor=BG_COLOR,
        font=dict(color=TEXT_COLOR, family=FONT_FAMILY, size=10),
        margin=dict(l=100, r=100, t=50, b=20),
        height=420,
        xaxis=dict(
            title=dict(text="Score (−2 to +2)", font=dict(size=9, color="#5A738A")),
            tickfont=dict(color=TEXT_COLOR, size=9),
            gridcolor=GRID_COLOR,
            zeroline=True,
            zerolinecolor="#2a3a4a",
            range=[-2.5, 2.8],
        ),
        yaxis=dict(
            tickfont=dict(size=11, color=TEXT_COLOR),
            gridcolor=GRID_COLOR,
            autorange="reversed",
        ),
        showlegend=False,
    )

    # Add vertical neutral line
    fig_outlook.add_vline(x=0, line=dict(color="#4a6070", width=1, dash="dot"))

    st.plotly_chart(fig_outlook, use_container_width=True)

# ── Top Picks / Avoid / Narrative Row ────────────────────────────────────────
tp1, tp2 = st.columns([1, 1])

with tp1:
    st.markdown(
        f"""
        <div style='background: linear-gradient(180deg, #0D141D 0%, #0A1018 100%);
                    border: 1px solid #1B2735; border-radius: 8px;
                    padding: 16px; margin-bottom: 12px;'>
          <div style='font-family: IBM Plex Mono, monospace; font-size: 10px;
                      color: #7A96B0; letter-spacing: 0.12em; text-transform: uppercase; margin-bottom: 8px;'>
            Top Picks
          </div>
          <div style='display: flex; flex-wrap: wrap; gap: 8px;'>
    """,
        unsafe_allow_html=True
    )
    for sector in sector_result.top_picks:
        st.markdown(
            f"""
            <span style='background: rgba(0,229,160,0.12); border: 1px solid #00e5a0;
                         border-radius: 4px; padding: 4px 12px;
                         font-family: IBM Plex Mono, monospace; font-size: 12px;
                         color: #00e5a0; font-weight: 600; display: inline-block;'>
              ▲ {sector}
            </span>
            """,
            unsafe_allow_html=True
        )
    if not sector_result.top_picks:
        st.markdown(
            """
            <span style='color: #5A738A; font-family: IBM Plex Mono, monospace; font-size: 11px;'>
              Neutral — no clear overweight signals
            </span>
            """,
            unsafe_allow_html=True
        )
    st.markdown("</div></div>", unsafe_allow_html=True)

with tp2:
    st.markdown(
        f"""
        <div style='background: linear-gradient(180deg, #0D141D 0%, #0A1018 100%);
                    border: 1px solid #1B2735; border-radius: 8px;
                    padding: 16px; margin-bottom: 12px;'>
          <div style='font-family: IBM Plex Mono, monospace; font-size: 10px;
                      color: #7A96B0; letter-spacing: 0.12em; text-transform: uppercase; margin-bottom: 8px;'>
            Avoid / Underweight
          </div>
          <div style='display: flex; flex-wrap: wrap; gap: 8px;'>
    """,
        unsafe_allow_html=True
    )
    for sector in sector_result.avoid_list:
        st.markdown(
            f"""
            <span style='background: rgba(255,43,43,0.12); border: 1px solid #ff2b2b;
                         border-radius: 4px; padding: 4px 12px;
                         font-family: IBM Plex Mono, monospace; font-size: 12px;
                         color: #ff7b5e; font-weight: 600; display: inline-block;'>
              ▼ {sector}
            </span>
            """,
            unsafe_allow_html=True
        )
    if not sector_result.avoid_list:
        st.markdown(
            """
            <span style='color: #5A738A; font-family: IBM Plex Mono, monospace; font-size: 11px;'>
              Neutral — no clear underweight signals
            </span>
            """,
            unsafe_allow_html=True
        )
    st.markdown("</div></div>", unsafe_allow_html=True)

# Narrative signal box
st.markdown(
    f"""
    <div class='signal-box' style='margin-top: 4px;'>
      <div class='signal-label'>Sector Rotation Narrative</div>
      {sector_result.narrative}
    </div>
    """,
    unsafe_allow_html=True
)

with st.expander("Understanding the Sector Sensitivity Matrix"):
    st.markdown("""

### Sector Macro Sensitivity Matrix

Shows how each sector is structurally exposed to five key macro factors.

**Factors:**

| Factor | Description |
|---|---|
| **Liquidity** | Domestic banking system liquidity conditions |
| **Oil Price** | Crude oil price impact (India is a net importer) |
| **INR Weakness** | Rupee depreciation pressure |
| **Bond Yield** | India 10Y government bond yield levels |
| **Rate Hike Risk** | Probability of further RBI rate tightening |

**Sensitivity Scale (−2 to +2):**
- **+2** — Strongly benefits from this factor
- **+1** — Moderately benefits
- **0** — Neutral / no material impact
- **−1** — Moderately harmed
- **−2** — Strongly harmed

**Outlook Score** is the weighted dot product of the sector's
static sensitivities and the current macro environment direction.

""")

# ═══════════════════════════════════════════════════════════════════════════════
#  FOOTER
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown("<hr>", unsafe_allow_html=True)

st.markdown("""
<div style='
text-align:center;
font-family:IBM Plex Mono, monospace;
font-size:10px;
color:#5A738A;
padding-top:8px;
padding-bottom:20px;
line-height:1.8;
'>

INDIA MACRO PULSE · INSTITUTIONAL LIQUIDITY & FX MONITORING ENGINE<br>
Research Prototype · Macro Systems Architecture · Treasury & Market Analytics<br>
Data Sources: yfinance · Statistical Releases of RBI Liquidity Operations · Internal Macro Models

</div>
""", unsafe_allow_html=True)
