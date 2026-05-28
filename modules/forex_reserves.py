"""
forex_reserves.py
-----------------
Tracks RBI forex reserve levels, trends, and intervention capacity.
All values in USD Billion.

In production: wire to RBI weekly press releases or CEIC/Refinitiv feed.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from dataclasses import dataclass


# ── Anchor values (USD Billion) ──────────────────────────────────────────────
RESERVE_BASE        = 648.0    # approximate current RBI forex reserves
MONTHLY_IMPORTS     = 58.0     # India average monthly imports (USD Bn)
RESERVE_PEAK        = 700.0    # recent peak (Sep 2021)
RESERVE_STRESS_LOW  = 500.0    # stress threshold

ADEQUACY_REGIMES = {
    "Highly Adequate":  14,    # months of import cover
    "Adequate":         10,
    "Comfortable":       7,
    "Moderate":          5,
    # below 5 → Stressed
}

ADEQUACY_COLORS = {
    "Highly Adequate": "#00e5a0",
    "Adequate":        "#4dd9ac",
    "Comfortable":     "#f0c040",
    "Moderate":        "#ff7b5e",
    "Stressed":        "#ff2b2b",
}


@dataclass
class ForexReserveResult:
    current_reserves: float        # USD Bn
    change_wow: float              # week-on-week change
    change_mom: float              # month-on-month change
    import_cover_months: float     # months of import cover
    adequacy_regime: str
    adequacy_color: str
    reserve_score: float           # 0–100
    intervention_capacity: float   # estimated USD Bn available for intervention
    inr_defense_strength: str      # qualitative
    peak_drawdown_pct: float       # % below peak
    history: pd.DataFrame


def _generate_reserve_history(weeks: int = 24) -> pd.DataFrame:
    """Simulate 24-week weekly forex reserve data."""
    dates = pd.date_range(end=datetime.today(), periods=weeks, freq="W-FRI")
    n = len(dates)
    rng = np.random.default_rng(datetime.today().toordinal() % 500 + 99)

    # Gentle drift with intervention episodes
    changes = rng.normal(-0.3, 1.8, n)   # slight drawdown bias
    # Add occasional intervention spikes
    intervention_weeks = rng.choice(n, size=4, replace=False)
    changes[intervention_weeks] -= rng.uniform(2, 5, 4)

    levels = RESERVE_BASE + np.cumsum(changes)
    levels = np.clip(levels, RESERVE_BASE - 50, RESERVE_PEAK)

    df = pd.DataFrame({
        "reserves": levels,
        "change":   np.concatenate([[0], np.diff(levels)]),
    }, index=dates)

    df["import_cover"] = df["reserves"] / MONTHLY_IMPORTS
    df["vs_peak_pct"]  = (df["reserves"] - RESERVE_PEAK) / RESERVE_PEAK * 100
    return df


def _classify_adequacy(import_cover: float) -> str:
    if import_cover >= ADEQUACY_REGIMES["Highly Adequate"]:
        return "Highly Adequate"
    elif import_cover >= ADEQUACY_REGIMES["Adequate"]:
        return "Adequate"
    elif import_cover >= ADEQUACY_REGIMES["Comfortable"]:
        return "Comfortable"
    elif import_cover >= ADEQUACY_REGIMES["Moderate"]:
        return "Moderate"
    else:
        return "Stressed"


def _reserve_score(reserves: float) -> float:
    """0 = stressed, 100 = highly adequate."""
    return round(max(0, min(100, (reserves - RESERVE_STRESS_LOW) / (RESERVE_PEAK - RESERVE_STRESS_LOW) * 100)), 1)


def _intervention_capacity(reserves: float, import_cover: float) -> tuple[float, str]:
    """
    Estimate usable intervention capacity:
    Rule of thumb: RBI comfortable deploying up to 15% of reserves while keeping 8-month cover.
    """
    min_comfortable = MONTHLY_IMPORTS * 8
    deployable = max(0, reserves - min_comfortable)
    capacity = min(deployable, reserves * 0.15)
    if capacity > 50:
        strength = "Strong — RBI has substantial firepower to defend INR."
    elif capacity > 25:
        strength = "Moderate — Sufficient for near-term defense; sustained pressure may stretch capacity."
    elif capacity > 10:
        strength = "Limited — Intervention sustainable only for acute stress episodes."
    else:
        strength = "Constrained — Minimal intervention capacity; INR vulnerable to sustained selling."
    return round(capacity, 1), strength


def get_forex_reserve_data() -> ForexReserveResult:
    """Return complete forex reserve analysis."""
    hist = _generate_reserve_history(24)
    current = float(hist["reserves"].iloc[-1])
    wow     = float(hist["change"].iloc[-1])
    mom     = float(hist["reserves"].iloc[-1] - hist["reserves"].iloc[-5]) if len(hist) >= 5 else 0.0
    cover   = float(hist["import_cover"].iloc[-1])
    adequacy = _classify_adequacy(cover)
    score    = _reserve_score(current)
    capacity, strength = _intervention_capacity(current, cover)
    drawdown = float((current - RESERVE_PEAK) / RESERVE_PEAK * 100)

    return ForexReserveResult(
        current_reserves      = current,
        change_wow            = wow,
        change_mom            = mom,
        import_cover_months   = cover,
        adequacy_regime       = adequacy,
        adequacy_color        = ADEQUACY_COLORS[adequacy],
        reserve_score         = score,
        intervention_capacity = capacity,
        inr_defense_strength  = strength,
        peak_drawdown_pct     = drawdown,
        history               = hist,
    )
