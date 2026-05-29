"""
sector_model.py
---------------
Institutional macro-to-sector sensitivity engine.

Purpose:
Maps current macro regime conditions into sector-level
relative outlook scores using:

1. Structural sensitivity matrix
2. Regime-based macro direction engine
3. Sector ranking framework
"""

from dataclasses import dataclass
import pandas as pd


# =============================================================================
# STATIC SECTOR SENSITIVITY MATRIX
# =============================================================================
#
# SCALE:
#
# +2 = strongly benefits
# +1 = moderately benefits
#  0 = neutral
# -1 = moderately harmed
# -2 = strongly harmed
#
# =============================================================================

SECTOR_SENSITIVITY = {

    #                    liq  oil  inr  yld  rate

    "Banks":         dict(liq= 2, oil= 0, inr=-1, yld=-1, rate=-2),

    "NBFCs":         dict(liq= 2, oil= 0, inr=-1, yld=-2, rate=-2),

    "IT":            dict(liq= 0, oil= 0, inr= 2, yld= 0, rate= 0),

    "Pharma":        dict(liq= 0, oil=-1, inr= 1, yld= 0, rate= 0),

    "FMCG":          dict(liq= 1, oil=-1, inr=-1, yld= 0, rate=-1),

    "Metals":        dict(liq= 1, oil= 1, inr= 0, yld=-1, rate=-1),

    "OMCs":          dict(liq= 0, oil=-2, inr=-2, yld= 0, rate= 0),

    "Real Estate":   dict(liq= 2, oil=-1, inr= 0, yld=-2, rate=-2),

    "Auto":          dict(liq= 1, oil=-2, inr=-1, yld=-1, rate=-1),

    "Capital Goods": dict(liq= 1, oil=-1, inr= 0, yld=-1, rate=-1),

}


# =============================================================================
# LABELS
# =============================================================================

MACRO_LABELS = {

    "liq":  "Liquidity",

    "oil":  "Oil Price",

    "inr":  "INR Weakness",

    "yld":  "Bond Yield",

    "rate": "Rate Hike Risk",

}


# =============================================================================
# VIEW MAP
# =============================================================================

VIEW_MAP = {

    2:  ("Strong Overweight", "#00e5a0"),

    1:  ("Overweight", "#4dd9ac"),

    0:  ("Neutral", "#f0c040"),

    -1: ("Underweight", "#ff7b5e"),

    -2: ("Strong Underweight", "#ff2b2b"),

}


# =============================================================================
# RESULT OBJECT
# =============================================================================

@dataclass
class SectorResult:

    sector_scores: pd.DataFrame

    sector_outlook: pd.DataFrame

    top_picks: list

    avoid_list: list

    narrative: str


# =============================================================================
# MACRO REGIME ENGINE
# =============================================================================

def _macro_direction(

    liquidity_score: float,

    brent: float,

    inr_stress: float,

    india_10y: float,

    rate_hike_prob: float,

) -> dict:

    """
    Converts macro conditions into discrete regime scores.
    """

    # =====================================================
    # LIQUIDITY
    # =====================================================

    if liquidity_score >= 75:

        liq = 2

    elif liquidity_score >= 60:

        liq = 1

    elif liquidity_score >= 40:

        liq = 0

    elif liquidity_score >= 25:

        liq = -1

    else:

        liq = -2

    # =====================================================
    # OIL
    # =====================================================

    if brent >= 95:

        oil = 2

    elif brent >= 85:

        oil = 1

    elif brent >= 70:

        oil = 0

    else:

        oil = -1

    # =====================================================
    # INR STRESS
    # =====================================================

    if inr_stress >= 75:

        inr = 2

    elif inr_stress >= 55:

        inr = 1

    elif inr_stress >= 40:

        inr = 0

    else:

        inr = -1

    # =====================================================
    # BOND YIELDS
    # =====================================================

    if india_10y >= 7.5:

        yld = 2

    elif india_10y >= 7.2:

        yld = 1

    elif india_10y >= 6.8:

        yld = 0

    else:

        yld = -1

    # =====================================================
    # RATE HIKE RISK
    # =====================================================

    if rate_hike_prob >= 75:

        rate = 2

    elif rate_hike_prob >= 55:

        rate = 1

    elif rate_hike_prob >= 40:

        rate = 0

    else:

        rate = -1

    return {

        "liq": liq,

        "oil": oil,

        "inr": inr,

        "yld": yld,

        "rate": rate,

    }


# =============================================================================
# SECTOR SCORE ENGINE
# =============================================================================

def _sector_score(

    sensitivities: dict,

    directions: dict

) -> float:

    """
    Computes macro-adjusted sector score.
    """

    score = 0

    for factor in directions:

        score += (

            sensitivities[factor]

            * directions[factor]

        )

    # Normalize to approximately -2 to +2
    score = score / 5

    return round(score, 2)


# =============================================================================
# VIEW CLASSIFICATION
# =============================================================================

def _score_to_view(
    score: float
):

    if score >= 1.25:

        return VIEW_MAP[2]

    elif score >= 0.50:

        return VIEW_MAP[1]

    elif score > -0.50:

        return VIEW_MAP[0]

    elif score > -1.25:

        return VIEW_MAP[-1]

    else:

        return VIEW_MAP[-2]


# =============================================================================
# MAIN ENGINE
# =============================================================================

def analyse_sectors(

    liquidity_score: float,

    brent: float,

    inr_stress: float,

    india_10y: float,

    rate_hike_prob: float = 30.0,

) -> SectorResult:

    """
    Main institutional sector macro engine.
    """

    # =====================================================
    # MACRO REGIME VECTOR
    # =====================================================

    directions = _macro_direction(

        liquidity_score=liquidity_score,

        brent=brent,

        inr_stress=inr_stress,

        india_10y=india_10y,

        rate_hike_prob=rate_hike_prob,
    )

    # =====================================================
    # OUTLOOK ENGINE
    # =====================================================

    rows = []

    for sector, sens in SECTOR_SENSITIVITY.items():

        score = _sector_score(

            sensitivities=sens,

            directions=directions
        )

        view, color = _score_to_view(score)

        rows.append({

            "Sector": sector,

            "Score": score,

            "Macro View": view,

            "Color": color,

            "Liq Sens": sens["liq"],

            "Oil Sens": sens["oil"],

            "INR Sens": sens["inr"],

            "Yield Sens": sens["yld"],

            "Rate Sens": sens["rate"],

        })

    # =====================================================
    # OUTLOOK DF
    # =====================================================

    outlook_df = pd.DataFrame(rows)

    outlook_df = outlook_df.sort_values(

        "Score",
        ascending=False

    ).reset_index(drop=True)

    # =====================================================
    # HEATMAP MATRIX
    # =====================================================

    heatmap_rows = []

    for sector, sens in SECTOR_SENSITIVITY.items():

        heatmap_rows.append({

            "Sector": sector,

            **{

                MACRO_LABELS[k]: v

                for k, v in sens.items()

            }
        })

    sens_df = pd.DataFrame(

        heatmap_rows

    ).set_index("Sector")

    # =====================================================
    # PICKS & AVOIDS
    # =====================================================

    top_picks = list(

        outlook_df[
            outlook_df["Score"] >= 0.5
        ]["Sector"]

    )[:3]

    avoid_list = list(

        outlook_df[
            outlook_df["Score"] <= -0.5
        ]["Sector"]

    )[:3]

    # =====================================================
    # NARRATIVE
    # =====================================================

    macro_flags = []

    if directions["liq"] >= 1:

        macro_flags.append(
            "supportive domestic liquidity"
        )

    elif directions["liq"] <= -1:

        macro_flags.append(
            "tight liquidity conditions"
        )

    if directions["oil"] >= 1:

        macro_flags.append(
            "elevated crude oil prices"
        )

    if directions["inr"] >= 1:

        macro_flags.append(
            "INR depreciation pressure"
        )

    if directions["yld"] >= 1:

        macro_flags.append(
            "rising bond yields"
        )

    if directions["rate"] >= 1:

        macro_flags.append(
            "hawkish RBI rate environment"
        )

    if macro_flags:

        macro_text = ", ".join(macro_flags)

    else:

        macro_text = "balanced macro conditions"

    narrative = (

        f"Current regime reflects {macro_text}. "

        f"Sector leadership favours "

        f"{', '.join(top_picks) if top_picks else 'defensive positioning'}."

    )

    if avoid_list:

        narrative += (

            f" Areas facing macro headwinds include "

            f"{', '.join(avoid_list)}."

        )

    # =====================================================
    # RETURN OBJECT
    # =====================================================

    return SectorResult(

        sector_scores=sens_df,

        sector_outlook=outlook_df,

        top_picks=top_picks,

        avoid_list=avoid_list,

        narrative=narrative,

    )


# =============================================================================
# STREAMLIT APP WRAPPER
# =============================================================================

def sector_sensitivity_model(

    liquidity_score,

    brent,

    inr_stress,

    india_10y,

    rate_hike_prob=30.0,

):

    """
    Streamlit app compatibility wrapper.
    """

    return analyse_sectors(

        liquidity_score=liquidity_score,

        brent=brent,

        inr_stress=inr_stress,

        india_10y=india_10y,

        rate_hike_prob=rate_hike_prob,

    )
