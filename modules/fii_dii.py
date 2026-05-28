"""
fii_dii.py
-----------
Institutional FII / DII Flow Engine

Purpose:
- Separate foreign macro pressure from domestic absorption
- Model Indian institutional flow dynamics
- Generate institutional-style positioning regimes
- Feed treasury / macro liquidity dashboard

All values in ₹ Crore.
"""

import pandas as pd
import numpy as np
from datetime import datetime
from dataclasses import dataclass


# =============================================================================
# REGIME CONFIGURATION
# =============================================================================

REGIME_COLORS = {
    "Strong Risk-On": "#00e5a0",
    "Risk-On": "#4dd9ac",
    "Neutral": "#f0c040",
    "Defensive Absorption": "#ffb347",
    "Risk-Off": "#ff7b5e",
    "Severe Outflows": "#ff2b2b",
}

REGIME_INTERPRETATION = {

    "Strong Risk-On":
        "Strong foreign inflows supporting liquidity conditions, INR stability, and broad market participation.",

    "Risk-On":
        "Institutional positioning remains constructive with stable foreign participation and domestic support.",

    "Neutral":
        "Institutional flows remain balanced as markets await fresh macro direction.",

    "Defensive Absorption":
        "Foreign selling pressure emerging while domestic institutions continue absorbing supply. INR sensitivity elevated.",

    "Risk-Off":
        "Sustained institutional selling pressure weakening liquidity conditions and increasing macro vulnerability.",

    "Severe Outflows":
        "Acute foreign outflows overwhelming domestic support capacity. Elevated systemic stress and INR vulnerability.",
}


# =============================================================================
# DATA OBJECT
# =============================================================================

@dataclass
class FIIDIIResult:

    # Daily flows
    daily_fii_equity: float
    daily_fii_debt: float
    daily_dii_equity: float
    daily_dii_debt: float

    # Core metrics
    net_fii: float
    net_dii: float

    # IMPORTANT:
    # app.py compatibility
    net_institutional: float

    # Better naming
    market_absorption: float
    macro_pressure_score: float

    # Trend metrics
    cumulative_30d_net: float
    rolling_avg_5d: float

    # Scores
    flow_score: float
    external_pressure_score: float
    domestic_support_score: float

    # Regime
    flow_regime: str
    regime_color: str
    interpretation: str

    # History
    history: pd.DataFrame


# =============================================================================
# STOCHASTIC PROCESS
# =============================================================================

def _mean_reverting_series(
    rng,
    mean,
    std,
    phi,
    n
):

    x = np.zeros(n)

    x[0] = mean + rng.normal(0, std * 0.5)

    for i in range(1, n):

        x[i] = (
            phi * x[i - 1]
            + (1 - phi) * mean
            + rng.normal(0, std * np.sqrt(1 - phi**2))
        )

    return x


# =============================================================================
# FLOW HISTORY
# =============================================================================

def _generate_flow_history(days=30):

    dates = pd.bdate_range(
        end=datetime.today(),
        periods=days
    )

    rng = np.random.default_rng(
        datetime.today().toordinal() % 1000
    )

    # -------------------------------------------------------------------------
    # FII FLOWS
    # -------------------------------------------------------------------------

    fii_equity = _mean_reverting_series(
        rng,
        mean=250,
        std=2800,
        phi=0.72,
        n=days
    )

    fii_debt = _mean_reverting_series(
        rng,
        mean=100,
        std=900,
        phi=0.82,
        n=days
    )

    # Add occasional shock days
    shock_days = rng.choice(days, size=3, replace=False)

    for idx in shock_days:
        fii_equity[idx] += rng.normal(0, 6000)

    # -------------------------------------------------------------------------
    # DII FLOWS
    # Counter-cyclical to FII behavior
    # -------------------------------------------------------------------------

    dii_base = _mean_reverting_series(
        rng,
        mean=1200,
        std=1000,
        phi=0.60,
        n=days
    )

    dii_equity = (
        -0.55 * fii_equity
        + dii_base
    )

    dii_debt = _mean_reverting_series(
        rng,
        mean=250,
        std=500,
        phi=0.75,
        n=days
    )

    # -------------------------------------------------------------------------
    # DATAFRAME
    # -------------------------------------------------------------------------

    df = pd.DataFrame({

        "fii_equity": fii_equity,
        "fii_debt": fii_debt,
        "dii_equity": dii_equity,
        "dii_debt": dii_debt,

    }, index=dates)

    # -------------------------------------------------------------------------
    # FLOW METRICS
    # -------------------------------------------------------------------------

    df["net_fii"] = (
        df["fii_equity"]
        + df["fii_debt"]
    )

    df["net_dii"] = (
        df["dii_equity"]
        + df["dii_debt"]
    )

    # MARKET ABSORPTION
    df["net_institutional"] = (
        df["net_fii"]
        + df["net_dii"]
    )

    # TREND METRICS
    df["rolling_5d_avg"] = (
        df["net_institutional"]
        .rolling(5)
        .mean()
    )

    df["cumulative_30d_net"] = (
        df["net_institutional"]
        .cumsum()
    )

    return df


# =============================================================================
# NORMALIZATION
# =============================================================================

def _normalize(value, min_val, max_val):

    score = (
        (value - min_val)
        / (max_val - min_val)
        * 100
    )

    return max(0, min(100, score))


# =============================================================================
# FLOW SCORE
# =============================================================================

def _flow_score(
    net_fii,
    net_dii,
    rolling_5d,
    cumulative_30d
):
    """
    Institutional macro pressure framework.

    FII weighted more heavily than DII.
    """

    fii_score = _normalize(
        net_fii,
        -6000,
        6000
    )

    dii_score = _normalize(
        net_dii,
        -4000,
        4000
    )

    roll5_score = _normalize(
        rolling_5d,
        -4000,
        4000
    )

    cum30_score = _normalize(
        cumulative_30d,
        -40000,
        40000
    )

    score = (
        0.50 * fii_score +
        0.20 * dii_score +
        0.20 * roll5_score +
        0.10 * cum30_score
    )

    return round(score, 1)


# =============================================================================
# REGIME CLASSIFIER
# =============================================================================

def _classify_regime(
    flow_score,
    net_fii,
    net_dii
):

    if flow_score < 20:
        return "Severe Outflows"

    if net_fii < -1500 and net_dii > 1500:
        return "Defensive Absorption"

    if flow_score >= 75:
        return "Strong Risk-On"

    elif flow_score >= 60:
        return "Risk-On"

    elif flow_score >= 40:
        return "Neutral"

    else:
        return "Risk-Off"


# =============================================================================
# MAIN ENGINE
# =============================================================================

def get_fii_dii_data():

    hist = _generate_flow_history(30)

    latest = hist.iloc[-1]

    net_fii = float(latest["net_fii"])

    net_dii = float(latest["net_dii"])

    net_institutional = float(
        latest["net_institutional"]
    )

    rolling_5d = float(
        hist["rolling_5d_avg"]
        .dropna()
        .iloc[-1]
    )

    cumulative_30d = float(
        hist["net_institutional"]
        .sum()
    )

    # -------------------------------------------------------------------------
    # SCORES
    # -------------------------------------------------------------------------

    flow_score = _flow_score(
        net_fii=net_fii,
        net_dii=net_dii,
        rolling_5d=rolling_5d,
        cumulative_30d=cumulative_30d
    )

    external_pressure_score = round(
        _normalize(net_fii, -6000, 6000),
        1
    )

    domestic_support_score = round(
        _normalize(net_dii, -4000, 4000),
        1
    )

    # Macro pressure
    macro_pressure_score = round(
        100 - external_pressure_score,
        1
    )

    # -------------------------------------------------------------------------
    # REGIME
    # -------------------------------------------------------------------------

    regime = _classify_regime(
        flow_score,
        net_fii,
        net_dii
    )

    # -------------------------------------------------------------------------
    # OUTPUT
    # -------------------------------------------------------------------------

    return FIIDIIResult(

        daily_fii_equity=float(latest["fii_equity"]),
        daily_fii_debt=float(latest["fii_debt"]),

        daily_dii_equity=float(latest["dii_equity"]),
        daily_dii_debt=float(latest["dii_debt"]),

        net_fii=net_fii,
        net_dii=net_dii,

        # app.py compatibility
        net_institutional=net_institutional,

        market_absorption=net_institutional,

        macro_pressure_score=macro_pressure_score,

        cumulative_30d_net=cumulative_30d,
        rolling_avg_5d=rolling_5d,

        flow_score=flow_score,

        external_pressure_score=external_pressure_score,
        domestic_support_score=domestic_support_score,

        flow_regime=regime,
        regime_color=REGIME_COLORS[regime],
        interpretation=REGIME_INTERPRETATION[regime],

        history=hist,
    )