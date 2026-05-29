"""
liquidity_squeeze.py
--------------------
Detects and scores liquidity tightening / squeeze conditions
using a multi-factor indicator composite.

Score: 0 = ample liquidity  |  100 = acute squeeze
"""

from dataclasses import dataclass


SQUEEZE_REGIMES = {
    "No Squeeze":       (0,   25),
    "Early Warning":    (25,  50),
    "Tightening":       (50,  70),
    "Squeeze":          (70,  85),
    "Acute Squeeze":    (85, 101),
}

SQUEEZE_COLORS = {
    "No Squeeze":    "#00e5a0",
    "Early Warning": "#f0c040",
    "Tightening":    "#ff9933",
    "Squeeze":       "#ff7b5e",
    "Acute Squeeze": "#ff2b2b",
}

REGIME_ACTIONS = {
    "No Squeeze":
        "System liquidity ample. Credit transmission positive. Call rates anchored near repo. No intervention needed.",
    "Early Warning":
        "Early signs of tightening. Monitor WACR drift and LAF utilisation. Banks may face mild funding pressure.",
    "Tightening":
        "Liquidity tightening underway. Expect WACR above repo. CD/CP rates rising. Credit to NBFCs and small borrowers at risk.",
    "Squeeze":
        "Active liquidity squeeze. WACR likely above MSF rate. RBI likely to respond with VRR or OMO purchases. "
        "Funding markets stressed. Short-term bond yields spiking.",
    "Acute Squeeze":
        "Acute system squeeze. Emergency RBI action likely. Overnight rates dislocated. "
        "Credit growth at risk. Equity market — especially rate-sensitives — under severe pressure.",
}

# ── Indicator definitions and weights ────────────────────────────────────────
INDICATORS = {
    "liquidity_deficit":   0.30,   # inverted liquidity score
    "yield_pressure":      0.20,   # India 10Y rising
    "dxy_strength":        0.15,   # strong USD → outflows
    "oil_cost":            0.15,   # high oil → current account drain
    "inr_weakness":        0.15,   # INR depreciation
    "fii_outflows":        0.05,   # institutional selling
}


@dataclass
class SqueezeResult:
    squeeze_score: float
    regime: str
    regime_color: str
    action_note: str
    indicator_contributions: dict
    wacr_drift_bps: float          # estimated WACR drift above repo
    cd_rate_premium_bps: float     # estimated CD rate premium
    tightening_velocity: str       # Rapid / Moderate / Slow / Easing


def _clamp(v: float) -> float:
    return max(0.0, min(1.0, v))


def _classify_regime(score: float) -> str:
    for regime, (lo, hi) in SQUEEZE_REGIMES.items():
        if lo <= score < hi:
            return regime
    return "Acute Squeeze"


def calculate_squeeze(
    liquidity_score: float,
    india_10y: float,
    dxy: float,
    brent: float,
    inr_stress_score: float,
    fii_flow_score: float,
) -> SqueezeResult:
    """
    Compute liquidity squeeze score from macro inputs.

    Parameters — all 0–100 normalised unless noted
    ----------
    liquidity_score  : from liquidity_engine (high = surplus)
    india_10y        : actual yield %
    dxy              : actual DXY level
    brent            : actual Brent USD/bbl
    inr_stress_score : from inr_stress (high = stressed)
    fii_flow_score   : from fii_dii (high = inflows)
    """

    # Each indicator is a 0–1 "squeeze contribution" (1 = maximum squeeze pressure)
    raw = {
        "liquidity_deficit": _clamp((100 - liquidity_score) / 100),
        "yield_pressure":    _clamp((india_10y - 6.8) / 1.2),
        "dxy_strength":      _clamp((dxy - 100) / 10),
        "oil_cost":          _clamp((brent - 70) / 35),
        "inr_weakness":      _clamp(inr_stress_score / 100),
        "fii_outflows":      _clamp((100 - fii_flow_score) / 100),
    }

    score = sum(INDICATORS[k] * raw[k] for k in INDICATORS) * 100
    score = round(min(100, max(0, score)), 1)

    regime = _classify_regime(score)

    # Derived estimates
    wacr_drift = round(max(0, (score - 30) * 0.8), 0)       # bps above repo
    cd_premium = round(max(0, (score - 25) * 1.2), 0)       # bps above T-bill

    # Velocity (compare to neutral 50)
    if score > 65:
        velocity = "Rapid Tightening"
    elif score > 45:
        velocity = "Moderate Tightening"
    elif score > 30:
        velocity = "Slow / Gradual"
    else:
        velocity = "Easing / Ample"

    contributions = {k: round(INDICATORS[k] * raw[k] * 100, 2) for k in INDICATORS}

    return SqueezeResult(
        squeeze_score          = score,
        regime                 = regime,
        regime_color           = SQUEEZE_COLORS[regime],
        action_note            = REGIME_ACTIONS[regime],
        indicator_contributions= contributions,
        wacr_drift_bps         = wacr_drift,
        cd_rate_premium_bps    = cd_premium,
        tightening_velocity    = velocity,
    )
# =====================================================
# APP.PY COMPATIBILITY WRAPPER
# =====================================================

def liquidity_squeeze_probability(

    liquidity_score,

    dxy,

    brent,

    inr_stress,

    india_10y,

    fii_flow_score,

):
    """
    Wrapper for Streamlit app compatibility.
    """

    return calculate_squeeze(

        liquidity_score=liquidity_score,

        india_10y=india_10y,

        dxy=dxy,

        brent=brent,

        inr_stress_score=inr_stress,

        fii_flow_score=fii_flow_score,

    )

