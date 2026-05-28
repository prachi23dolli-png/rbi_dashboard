"""
signals.py
----------
Generates institutional-style macro commentary based on the current regime.
Produces signal outputs for: Overall Macro, Equity, INR, Bond Market.
"""

from dataclasses import dataclass


@dataclass
class MacroSignals:
    market_regime: str
    overall_summary: str
    equity_outlook: str
    inr_outlook: str
    bond_outlook: str
    risk_flag: str
    action_watch: list[str]


# ── Signal matrix ────────────────────────────────────────────────────────────
def _equity_signal(liquidity_regime: str, inr_regime: str) -> str:
    matrix = {
        ("Excess Liquidity",  "Stable INR"):      "Bullish — dual tailwinds of system surplus and currency stability. Overweight banking, NBFCs, and rate-sensitives.",
        ("Excess Liquidity",  "Mild Pressure"):   "Broadly constructive. Liquidity surplus supports domestic consumption plays. FII flows may be cautious on mild INR drag.",
        ("Excess Liquidity",  "Elevated Stress"): "Mixed. Domestic liquidity positive; INR pressure may trigger FII outflows. Favour export-oriented IT and pharma.",
        ("Excess Liquidity",  "High Stress"):      "Cautious. INR stress overshadows liquidity benefit. Defensive positioning advised; avoid import-heavy sectors.",
        ("Moderate Surplus",  "Stable INR"):      "Positive bias. Favourable liquidity and stable currency support broad market participation. Mid-caps attractive.",
        ("Moderate Surplus",  "Mild Pressure"):   "Neutral-to-positive. Watch for RBI intervention signals. Banks and auto may lead; metals under pressure.",
        ("Moderate Surplus",  "Elevated Stress"): "Neutral. INR stress limiting upside. Selective exposure; prefer domestic-revenue defensives.",
        ("Moderate Surplus",  "High Stress"):      "Cautious. Balance sheet risk rising for import-heavy companies. Reduce exposure to OMCs, aviation.",
        ("Neutral",           "Stable INR"):      "Neutral. Markets likely range-bound pending next policy catalyst. Use dips to add quality large-caps.",
        ("Neutral",           "Mild Pressure"):   "Slightly cautious. Neutral liquidity offers no buffer against currency headwinds. Protect margins.",
        ("Neutral",           "Elevated Stress"): "Negative bias. Emerging twin pressures; consider reducing beta. Watch FII flows closely.",
        ("Neutral",           "High Stress"):      "Bearish signal. System offers no liquidity backstop. Raise cash; watch for RBI emergency action.",
        ("Deficit",           "Stable INR"):      "Cautious. Liquidity tightening may squeeze credit. Banks under pressure; NBFCs most vulnerable.",
        ("Deficit",           "Mild Pressure"):   "Negative. Credit tightening compounding INR stress. Reduce cyclical exposure.",
        ("Deficit",           "Elevated Stress"): "Bearish. Dual headwinds. RBI likely prioritising INR defence over growth. Markets to correct.",
        ("Deficit",           "High Stress"):      "Strongly bearish. Emergency conditions possible. Capital preservation mode; watch for RBI crisis tools.",
        ("Severe Deficit",    "Stable INR"):      "Bearish. Severe credit crunch despite stable INR. NBFC/MSME stress likely. Equity risk high.",
        ("Severe Deficit",    "Mild Pressure"):   "Strongly bearish. All risk-off signals active. Minimal equity exposure warranted.",
        ("Severe Deficit",    "Elevated Stress"): "Crisis-level signal. Probability of RBI extraordinary measures high. Move to defensives and cash.",
        ("Severe Deficit",    "High Stress"):      "Crisis. Complete capital preservation. Systemic stress possible. Watch for coordinated policy response.",
    }
    key = (liquidity_regime, inr_regime)
    return matrix.get(key, "Signals inconclusive — monitor daily for regime shift.")


def _inr_signal(inr_regime: str, liquidity_regime: str) -> str:
    if inr_regime == "Stable INR":
        return "INR stable. RBI reserves provide adequate buffer. Hedging costs low. Favourable for import-dependent sectors and rate stability."
    elif inr_regime == "Mild Pressure":
        if "Surplus" in liquidity_regime or liquidity_regime == "Excess Liquidity":
            return "Mild INR softness partially offset by domestic liquidity surplus. RBI likely using FX swaps. Watch DXY for direction."
        return "Mild INR pressure. RBI likely managing via spot market intervention. USDINR may test 84.50–85.00 zone."
    elif inr_regime == "Elevated Stress":
        return "Elevated INR stress. Import costs rising. CA deficit risk building. RBI may hike rates to defend currency. Expect ₹ volatility."
    else:
        return "High INR stress. Depreciation pressures acute. FII outflows likely. RBI reserve drawdown possible. Policy response imminent."


def _bond_signal(liquidity_regime: str, inr_regime: str, india10y: float) -> str:
    if "Surplus" in liquidity_regime or liquidity_regime == "Excess Liquidity":
        if inr_regime in ("Stable INR", "Mild Pressure"):
            return f"Bullish bonds. System surplus supports lower yields. India 10Y at {india10y:.2f}% — may compress further toward 7.0%. Favour duration."
        else:
            return f"Neutral bonds. Surplus liquidity offsets INR-driven rate hike risk. India 10Y at {india10y:.2f}% — range-bound near term."
    elif liquidity_regime in ("Deficit", "Severe Deficit"):
        if inr_regime in ("Elevated Stress", "High Stress"):
            return f"Bearish bonds. Twin pressures of liquidity deficit and INR stress likely pushing yields higher. India 10Y at {india10y:.2f}% — risk of 7.60%+ if stress persists."
        return f"Mildly bearish bonds. Liquidity deficit pressuring short-end. India 10Y at {india10y:.2f}% — watch for steepening."
    else:
        return f"Neutral bonds. India 10Y at {india10y:.2f}%. Market awaiting next RBI policy signal. Duration neutral."


def _risk_flag(liquidity_regime: str, inr_regime: str) -> str:
    if liquidity_regime == "Severe Deficit" or inr_regime == "High Stress":
        return "🔴 HIGH RISK — Multiple macro stress signals active. Monitor hourly."
    elif liquidity_regime == "Deficit" or inr_regime == "Elevated Stress":
        return "🟠 ELEVATED RISK — Stress building. Increase monitoring cadence."
    elif liquidity_regime in ("Neutral", "Moderate Surplus") and inr_regime == "Mild Pressure":
        return "🟡 MODERATE RISK — Conditions manageable; watch for deterioration."
    else:
        return "🟢 LOW RISK — System stable. Macro conditions supportive."


def _action_watch(liquidity_regime: str, inr_regime: str) -> list[str]:
    items = []
    if "Deficit" in liquidity_regime:
        items.append("Monitor RBI LAF auction results for signs of liquidity normalisation.")
    if inr_regime in ("Elevated Stress", "High Stress"):
        items.append("Track daily FX reserves data for RBI intervention footprint.")
        items.append("Watch DXY and Brent crude — primary drivers of INR stress.")
    if "Surplus" in liquidity_regime or liquidity_regime == "Excess Liquidity":
        items.append("RBI may announce VRRR or OMO sales to absorb excess liquidity.")
    items.append("Next RBI MPC meeting: policy stance and rate decision key catalyst.")
    items.append("India CPI and WPI prints — inflation trajectory shapes bond market.")
    return items


def generate_signals(
    liquidity_regime: str,
    inr_regime: str,
    liquidity_score: float,
    inr_score: float,
    india10y: float,
) -> MacroSignals:
    """
    Generate a complete set of macro signals.

    Parameters
    ----------
    liquidity_regime : string from liquidity_engine
    inr_regime       : string from inr_stress
    liquidity_score  : 0–100
    inr_score        : 0–100
    india10y         : India 10Y yield (%)
    """
    # Market regime label
    if liquidity_score >= 60 and inr_score <= 35:
        regime = "Risk-On / Macro Goldilocks"
    elif liquidity_score >= 60 and inr_score <= 55:
        regime = "Domestic Liquidity Driven / Mixed External"
    elif liquidity_score <= 40 and inr_score >= 65:
        regime = "Twin Stress / Defensive"
    elif liquidity_score <= 40:
        regime = "Domestic Tightening / Watch"
    elif inr_score >= 65:
        regime = "External Shock Dominant / Defensive"
    else:
        regime = "Balanced / Neutral"

    overall = (
        f"Current regime: **{regime}**. "
        f"Liquidity score stands at {liquidity_score}/100 ({liquidity_regime}), "
        f"while INR stress reads {inr_score}/100 ({inr_regime}). "
        f"India 10Y yield at {india10y:.2f}%. "
        "Institutional risk assessment below."
    )

    return MacroSignals(
        market_regime=regime,
        overall_summary=overall,
        equity_outlook=_equity_signal(liquidity_regime, inr_regime),
        inr_outlook=_inr_signal(inr_regime, liquidity_regime),
        bond_outlook=_bond_signal(liquidity_regime, inr_regime, india10y),
        risk_flag=_risk_flag(liquidity_regime, inr_regime),
        action_watch=_action_watch(liquidity_regime, inr_regime),
    )
