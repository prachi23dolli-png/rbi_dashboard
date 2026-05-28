"""
inr_stress.py
-------------
Models INR stress using a composite score derived from:
  - DXY (USD strength index)
  - Brent crude (import cost pressure)
  - USD/INR level and recent momentum
  - India 10Y yield spread proxy

Score: 0 = perfectly stable INR  |  100 = maximum stress
"""

from dataclasses import dataclass
import numpy as np


# ── Regime thresholds and metadata ──────────────────────────────────────────
STRESS_REGIMES = {
    "Stable INR":      (0,   30),
    "Mild Pressure":   (30,  55),
    "Elevated Stress": (55,  75),
    "High Stress":     (75, 100),
}

REGIME_COLORS = {
    "Stable INR":      "#00e5a0",
    "Mild Pressure":   "#f0c040",
    "Elevated Stress": "#ff7b5e",
    "High Stress":     "#ff2b2b",
}

REGIME_INTERPRETATIONS = {
    "Stable INR":
        "INR fundamentally supported. DXY and oil within comfortable bands. "
        "RBI reserves adequate for intervention. Macro backdrop constructive.",
    "Mild Pressure":
        "Early signs of INR weakness. DXY strength or elevated crude exerting "
        "moderate pressure. RBI may be intervening via FX reserves. Monitor closely.",
    "Elevated Stress":
        "Significant INR pressure. Import cost pass-through risk rising. "
        "RBI likely active in FX market. Bond yields may edge up. "
        "Risk-off sentiment possible in equities.",
    "High Stress":
        "Acute INR stress. Strong USD and/or oil spike compressing India's external "
        "account. Emergency RBI measures likely. Inflation and CA deficit risks elevated. "
        "Equity market stress probable.",
}

# ── Anchor values used for normalisation ────────────────────────────────────
# Based on recent historical ranges (2022–2024)
ANCHORS = {
    "dxy_low":     98.0,   "dxy_high":   107.0,
    "brent_low":   70.0,   "brent_high": 100.0,
    "usdinr_low":  82.0,   "usdinr_high": 87.0,
    "yield_low":    6.8,   "yield_high":   7.6,
}

# ── Component weights (sum = 1.0) ────────────────────────────────────────────
WEIGHTS = {
    "dxy":    0.30,
    "brent":  0.25,
    "usdinr": 0.30,
    "yield":  0.15,
}


def _normalise(value: float, low: float, high: float) -> float:
    """Clamp and scale to [0, 1]."""
    return max(0.0, min(1.0, (value - low) / (high - low)))


@dataclass
class INRStressResult:
    score: float          # 0–100
    regime: str
    color: str
    interpretation: str
    component_scores: dict
    component_weights: dict


def calculate_inr_stress(
    dxy: float,
    brent: float,
    usdinr: float,
    india10y: float,
) -> INRStressResult:
    """
    Compute the composite INR stress score.

    Parameters
    ----------
    dxy      : DXY index level
    brent    : Brent crude price (USD/bbl)
    usdinr   : USD/INR spot rate
    india10y : India 10-year bond yield (%)
    """
    raw = {
        "dxy":    _normalise(dxy,      ANCHORS["dxy_low"],    ANCHORS["dxy_high"]),
        "brent":  _normalise(brent,    ANCHORS["brent_low"],  ANCHORS["brent_high"]),
        "usdinr": _normalise(usdinr,   ANCHORS["usdinr_low"], ANCHORS["usdinr_high"]),
        "yield":  _normalise(india10y, ANCHORS["yield_low"],  ANCHORS["yield_high"]),
    }

    composite = sum(raw[k] * WEIGHTS[k] for k in WEIGHTS) * 100
    composite = round(min(100.0, max(0.0, composite)), 1)

    # Determine regime
    regime = "High Stress"
    for label, (lo, hi) in STRESS_REGIMES.items():
        if lo <= composite < hi:
            regime = label
            break

    return INRStressResult(
        score=composite,
        regime=regime,
        color=REGIME_COLORS[regime],
        interpretation=REGIME_INTERPRETATIONS[regime],
        component_scores={k: round(v * 100, 1) for k, v in raw.items()},
        component_weights=WEIGHTS,
    )
