"""
prediction_engine.py
--------------------
Lightweight rule-based macro prediction engine.
Generates forward-looking probability estimates without ML.

All probabilities: Low / Moderate / Elevated / High
"""

from dataclasses import dataclass, field
import math


PROB_LEVELS = {
    (0,   25): "Low",
    (25,  50): "Moderate",
    (50,  75): "Elevated",
    (75, 100): "High",
}

PROB_COLORS = {
    "Low":      "#00e5a0",
    "Moderate": "#f0c040",
    "Elevated": "#ff7b5e",
    "High":     "#ff2b2b",
}


def _level(prob: float) -> str:
    for (lo, hi), label in PROB_LEVELS.items():
        if lo <= prob < hi:
            return label
    return "High"


def _sigmoid_combine(*args: float) -> float:
    """Soft combination of 0–1 inputs via logistic function."""
    avg = sum(args) / len(args)
    return round(1 / (1 + math.exp(-8 * (avg - 0.5))) * 100, 1)


@dataclass
class PredictionResult:
    inr_pressure_prob: float          # 0–100
    inr_pressure_level: str
    banking_strength_prob: float      # 0–100 (probability of outperformance)
    banking_strength_level: str
    liquidity_squeeze_prob: float     # 0–100
    liquidity_squeeze_level: str
    rate_hike_prob: float             # 0–100
    rate_hike_level: str
    macro_regime_30d: str
    regime_confidence: str
    outlook_bullets: list[str]
    color_map: dict = field(default_factory=dict)


def generate_predictions(
    inr_stress_score: float,
    liquidity_score: float,
    dxy: float,
    brent: float,
    india_10y: float,
    fii_flow_score: float,
    reserve_score: float,
    carry_score: float,
    gsec_bond_stress: float,
) -> PredictionResult:
    """
    Rule-based macro forecast engine.

    All score inputs normalised to 0–100 unless otherwise noted.
    """

    # ── INR Pressure Probability ────────────────────────────────────────────
    inr_p = _sigmoid_combine(
        inr_stress_score / 100,
        max(0, (dxy - 100) / 10),            # DXY above 100 → pressure
        max(0, (brent - 75) / 30),           # Brent above 75 → pressure
        (100 - fii_flow_score) / 100,        # outflows = pressure
        (100 - reserve_score) / 100,         # low reserves = pressure
    )

    # ── Banking Sector Strength Probability ─────────────────────────────────
    banking_p = _sigmoid_combine(
        liquidity_score / 100,               # surplus = good for banks
        (100 - inr_stress_score) / 100,      # INR stability = positive
        (100 - gsec_bond_stress) / 100,      # low yield stress = good
        fii_flow_score / 100,                # FII inflows = positive
        max(0, (8.0 - india_10y) / 1.5),     # lower yields = positive (normalised)
    )

    # ── Liquidity Squeeze Probability ───────────────────────────────────────
    squeeze_p = _sigmoid_combine(
        (100 - liquidity_score) / 100,       # tight liquidity
        max(0, (india_10y - 7.0) / 1.0),    # rising yields
        max(0, (dxy - 102) / 8),             # strong DXY
        max(0, (brent - 80) / 20),           # high oil
        inr_stress_score / 100,              # INR stress
    )

    # ── Rate Hike Probability ───────────────────────────────────────────────
    rate_hike_p = _sigmoid_combine(
        inr_stress_score / 100,
        max(0, (brent - 85) / 20),
        (100 - carry_score) / 100,           # weak carry → hike risk
        max(0, (india_10y - 7.15) / 0.5),
        (100 - liquidity_score) / 100,       # deficit → tightening
    )

    # ── 30-day Macro Regime Forecast ────────────────────────────────────────
    bullish_score = (liquidity_score + fii_flow_score + carry_score + reserve_score) / 4
    bearish_score = (inr_stress_score + gsec_bond_stress + squeeze_p) / 3

    if bullish_score >= 65 and bearish_score < 40:
        regime = "Risk-On / Expansion"
        confidence = "Moderate-High"
    elif bullish_score >= 50 and bearish_score < 55:
        regime = "Cautiously Constructive"
        confidence = "Moderate"
    elif bearish_score >= 65:
        regime = "Risk-Off / Contraction"
        confidence = "Moderate-High"
    elif bullish_score < 40:
        regime = "Defensive / Tightening"
        confidence = "Moderate"
    else:
        regime = "Transitional / Neutral"
        confidence = "Low-Moderate"

    # ── Outlook Bullets ─────────────────────────────────────────────────────
    bullets = []
    if inr_p > 60:
        bullets.append(f"INR depreciation pressure elevated ({_level(inr_p)}). Monitor DXY and Brent closely.")
    if banking_p > 60:
        bullets.append(f"Banking sector outperformance probability {_level(banking_p)} — liquidity and yield conditions supportive.")
    elif banking_p < 35:
        bullets.append(f"Banking sector headwinds building — yield stress and tight liquidity weigh on sector.")
    if squeeze_p > 55:
        bullets.append(f"Liquidity squeeze risk {_level(squeeze_p)} — watch for WACR drifting above repo rate.")
    if rate_hike_p > 55:
        bullets.append(f"Rate hike probability {_level(rate_hike_p)} — INR defence may override growth priority.")
    if carry_score < 40:
        bullets.append("India-US yield spread compressed — FII debt inflows may slow or reverse.")
    if reserve_score > 70:
        bullets.append("RBI forex reserves provide adequate buffer — intervention capacity intact.")

    color_map = {
        "INR Pressure":       PROB_COLORS[_level(inr_p)],
        "Banking Strength":   PROB_COLORS[_level(banking_p)],
        "Liquidity Squeeze":  PROB_COLORS[_level(squeeze_p)],
        "Rate Hike":          PROB_COLORS[_level(rate_hike_p)],
    }

    return PredictionResult(
        inr_pressure_prob       = inr_p,
        inr_pressure_level      = _level(inr_p),
        banking_strength_prob   = banking_p,
        banking_strength_level  = _level(banking_p),
        liquidity_squeeze_prob  = squeeze_p,
        liquidity_squeeze_level = _level(squeeze_p),
        rate_hike_prob          = rate_hike_p,
        rate_hike_level         = _level(rate_hike_p),
        macro_regime_30d        = regime,
        regime_confidence       = confidence,
        outlook_bullets         = bullets,
        color_map               = color_map,
    )
