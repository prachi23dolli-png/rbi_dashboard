"""
liquidity_engine.py
--------------------
Institutional RBI Liquidity Regime Engine

Uses:
- Real RBI liquidity operations
- Official RBI net liquidity stance
- Institutional liquidity classification

All values in ₹ Crore.
"""

from dataclasses import dataclass


# =============================================================================
# REGIME THRESHOLDS
# =============================================================================

THRESHOLDS = {

    "Excess Liquidity":
        150_000,

    "Moderate Surplus":
        50_000,

    "Neutral":
        10_000,

    "Deficit":
        -50_000,

    # below -50k = severe deficit
}


# =============================================================================
# COLORS
# =============================================================================

REGIME_COLORS = {

    "Excess Liquidity":
        "#00e5a0",

    "Moderate Surplus":
        "#4dd9ac",

    "Neutral":
        "#f0c040",

    "Deficit":
        "#ff7b5e",

    "Severe Deficit":
        "#ff2b2b",

}


# =============================================================================
# INTERPRETATIONS
# =============================================================================

REGIME_INTERPRETATIONS = {

    "Excess Liquidity":
        "System liquidity remains highly accommodative. RBI likely to absorb surplus liquidity via VRRR/SDF operations. Supportive for bonds and rate-sensitive equities.",

    "Moderate Surplus":
        "Comfortable liquidity surplus keeping funding conditions stable. Call money rates likely anchored near repo corridor.",

    "Neutral":
        "Balanced liquidity conditions with RBI maintaining a neutral operating stance. Funding markets functioning normally.",

    "Deficit":
        "Liquidity tightening emerging with banks increasingly dependent on RBI funding windows. Watch for upward pressure on short-end funding rates.",

    "Severe Deficit":
        "Acute liquidity stress conditions. Elevated risk of funding pressure, rising money-market volatility, and potential RBI intervention.",

}


# =============================================================================
# OUTPUT OBJECT
# =============================================================================

@dataclass
class LiquidityResult:

    net_liquidity: float

    regime: str

    score: float

    color: str

    interpretation: str

    components: dict


# =============================================================================
# NET LIQUIDITY
# =============================================================================

def calculate_net_liquidity(operations: dict) -> float:
    """
    Uses official RBI net liquidity if available.
    Falls back to operation reconstruction otherwise.
    """

    # -------------------------------------------------------------------------
    # PREFERRED:
    # OFFICIAL RBI NET LIQUIDITY
    # -------------------------------------------------------------------------

    if "net_liquidity" in operations:

        return float(
            operations["net_liquidity"]
        )

    # -------------------------------------------------------------------------
    # FALLBACK:
    # RECONSTRUCT FROM OPERATIONS
    # -------------------------------------------------------------------------

    injections = (

        operations.get("repo", 0)

        + operations.get("vrr", 0)

        + operations.get("omo_purchase", 0)

    )

    absorptions = (

        operations.get("reverse_repo", 0)

        + operations.get("vrrr", 0)

        + operations.get("sdf", 0)

        + operations.get("omo_sale", 0)

    )

    net = injections - absorptions

    return float(net)


# =============================================================================
# REGIME CLASSIFICATION
# =============================================================================

def classify_regime(net_liquidity: float) -> str:

    if net_liquidity >= THRESHOLDS["Excess Liquidity"]:

        return "Excess Liquidity"

    elif net_liquidity >= THRESHOLDS["Moderate Surplus"]:

        return "Moderate Surplus"

    elif net_liquidity >= THRESHOLDS["Neutral"]:

        return "Neutral"

    elif net_liquidity >= THRESHOLDS["Deficit"]:

        return "Deficit"

    else:

        return "Severe Deficit"


# =============================================================================
# LIQUIDITY SCORE
# =============================================================================

def liquidity_score(net_liquidity: float) -> float:
    """
    Institutional liquidity score.

    Range:
    -250k deficit → 0
    +250k surplus → 100
    """

    MIN_LIQ = -250_000

    MAX_LIQ = 250_000

    score = (
        (net_liquidity - MIN_LIQ)
        / (MAX_LIQ - MIN_LIQ)
        * 100
    )

    score = max(
        0,
        min(100, score)
    )

    return round(score, 1)


# =============================================================================
# MAIN ENGINE
# =============================================================================

def analyse_liquidity(operations: dict) -> LiquidityResult:

    net = calculate_net_liquidity(
        operations
    )

    regime = classify_regime(
        net
    )

    score = liquidity_score(
        net
    )

    return LiquidityResult(

        net_liquidity=net,

        regime=regime,

        score=score,

        color=REGIME_COLORS[regime],

        interpretation=REGIME_INTERPRETATIONS[regime],

        components=operations,

    )