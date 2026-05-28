"""
gsec_engine.py
--------------
G-Sec spread engine tracking India–US yield differential,
carry attractiveness, and bond stress indicators.
All yields in percentage (%).
"""

import pandas as pd
import numpy as np
from datetime import datetime
from dataclasses import dataclass


# ── Anchor values ────────────────────────────────────────────────────────────
INDIA_10Y_BASE  = 7.18
US_10Y_BASE     = 4.45
INDIA_3M_BASE   = 6.55
US_3M_BASE      = 5.30

# ── Carry regime thresholds (India-US 10Y spread, bps) ──────────────────────
CARRY_REGIMES = {
    "Strong Carry":  300,   # spread > 300bps
    "Neutral Carry": 200,   # 200–300bps
    "Weak Carry":    100,   # 100–200bps
    # below 100bps → INR Risk Zone
}

CARRY_COLORS = {
    "Strong Carry":  "#00e5a0",
    "Neutral Carry": "#f0c040",
    "Weak Carry":    "#ff7b5e",
    "INR Risk Zone": "#ff2b2b",
}

CARRY_INTERPRETATIONS = {
    "Strong Carry":
        "India-US spread provides strong carry incentive for EM fixed income investors. "
        "FII debt inflows likely supportive. INR hedging costs manageable.",
    "Neutral Carry":
        "Carry differential adequate but not exceptional. EM flows selective. "
        "Spread compression risk if US yields rise further.",
    "Weak Carry":
        "Narrowing spread reducing India's carry attractiveness. "
        "Risk of FII debt outflows if spread compresses below 150bps. INR under modest pressure.",
    "INR Risk Zone":
        "Carry advantage near-eliminated. FII debt exits likely. "
        "INR highly vulnerable to US rate surprises. RBI may need to defend spread via rate action.",
}


@dataclass
class GSECResult:
    india_10y: float
    us_10y: float
    spread_bps: float
    india_3m: float
    us_3m: float
    short_spread_bps: float
    carry_regime: str
    carry_color: str
    carry_score: float         # 0–100
    bond_stress_score: float   # 0–100
    interpretation: str
    real_yield_india: float    # 10Y - estimated CPI
    history: pd.DataFrame


def _generate_yield_history(days: int = 30) -> pd.DataFrame:
    """Simulate 30-day history of India and US yields."""
    dates = pd.bdate_range(end=datetime.today(), periods=days)
    rng = np.random.default_rng(datetime.today().toordinal() % 777)

    def yield_path(base, vol=0.025, phi=0.92, n=days):
        x = np.zeros(n)
        x[0] = base
        for i in range(1, n):
            x[i] = phi * x[i-1] + (1 - phi) * base + rng.normal(0, vol)
        return x

    india_10y = yield_path(INDIA_10Y_BASE, vol=0.018)
    us_10y    = yield_path(US_10Y_BASE,    vol=0.022)
    india_3m  = yield_path(INDIA_3M_BASE,  vol=0.010)
    us_3m     = yield_path(US_3M_BASE,     vol=0.012)

    df = pd.DataFrame({
        "india_10y": india_10y,
        "us_10y":    us_10y,
        "india_3m":  india_3m,
        "us_3m":     us_3m,
    }, index=dates)

    df["spread_10y_bps"]   = (df["india_10y"] - df["us_10y"]) * 100
    df["spread_3m_bps"]    = (df["india_3m"]  - df["us_3m"])  * 100
    df["carry_5d_ma"]      = df["spread_10y_bps"].rolling(5).mean()
    return df


def _classify_carry(spread_bps: float) -> str:
    if spread_bps >= CARRY_REGIMES["Strong Carry"]:
        return "Strong Carry"
    elif spread_bps >= CARRY_REGIMES["Neutral Carry"]:
        return "Neutral Carry"
    elif spread_bps >= CARRY_REGIMES["Weak Carry"]:
        return "Weak Carry"
    else:
        return "INR Risk Zone"


def _carry_score(spread_bps: float) -> float:
    """0 = no carry, 100 = exceptional carry."""
    return round(max(0, min(100, (spread_bps - 50) / (400 - 50) * 100)), 1)


def _bond_stress_score(india_10y: float, spread_bps: float, us_10y: float) -> float:
    """
    Bond stress = f(India yield level, spread compression, US yield level)
    High India yield + compressed spread + high US yield → high stress
    """
    yield_stress   = max(0, (india_10y - 6.8) / (8.0 - 6.8))   # normalised
    spread_stress  = max(0, (300 - spread_bps) / 300)            # lower spread = more stress
    us_rate_stress = max(0, (us_10y - 3.5) / (5.5 - 3.5))
    composite = (yield_stress * 0.35 + spread_stress * 0.40 + us_rate_stress * 0.25) * 100
    return round(min(100, max(0, composite)), 1)


def get_gsec_data(india_10y: float | None = None, us_10y: float | None = None) -> GSECResult:
    """
    Return complete G-Sec spread analysis.

    Parameters
    ----------
    india_10y : override from market_data (optional)
    us_10y    : override from market_data (optional)
    """
    hist = _generate_yield_history(30)

    # Use overrides or latest from history
    i10y = india_10y if india_10y is not None else float(hist["india_10y"].iloc[-1])
    u10y = us_10y    if us_10y    is not None else float(hist["us_10y"].iloc[-1])
    i3m  = float(hist["india_3m"].iloc[-1])
    u3m  = float(hist["us_3m"].iloc[-1])

    spread_bps       = (i10y - u10y) * 100
    short_spread_bps = (i3m  - u3m)  * 100
    carry_regime     = _classify_carry(spread_bps)
    carry_sc         = _carry_score(spread_bps)
    bond_stress      = _bond_stress_score(i10y, spread_bps, u10y)

    # Real yield: India 10Y minus estimated CPI (4.5% RBI target area)
    estimated_cpi = 4.6
    real_yield = round(i10y - estimated_cpi, 2)

    return GSECResult(
        india_10y        = round(i10y, 2),
        us_10y           = round(u10y, 2),
        spread_bps       = round(spread_bps, 1),
        india_3m         = round(i3m, 2),
        us_3m            = round(u3m, 2),
        short_spread_bps = round(short_spread_bps, 1),
        carry_regime     = carry_regime,
        carry_color      = CARRY_COLORS[carry_regime],
        carry_score      = carry_sc,
        bond_stress_score= bond_stress,
        interpretation   = CARRY_INTERPRETATIONS[carry_regime],
        real_yield_india = real_yield,
        history          = hist,
    )
