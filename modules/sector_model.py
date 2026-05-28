"""
sector_model.py
---------------
Macro-to-sector sensitivity mapping engine.
Maps current macro regime inputs to sector-level outlooks.

Sensitivity scale: -2 (strongly negative) to +2 (strongly positive)
"""

from dataclasses import dataclass, field
import pandas as pd


# ── Sector definitions and static sensitivity coefficients ──────────────────
#    Columns: liquidity, oil_price, inr_weak, bond_yield, rate_hike
#    Values: +2 very positive, +1 positive, 0 neutral, -1 negative, -2 very negative

SECTOR_SENSITIVITY = {
    #                         liq   oil  inr  yld  rate
    "Banks":           dict(  liq= 2, oil= 0, inr=-1, yld=-1, rate=-2),
    "NBFCs":           dict(  liq= 2, oil= 0, inr=-1, yld=-2, rate=-2),
    "IT":              dict(  liq= 0, oil= 0, inr= 2, yld= 0, rate= 0),
    "Pharma":          dict(  liq= 0, oil=-1, inr= 1, yld= 0, rate= 0),
    "FMCG":            dict(  liq= 1, oil=-1, inr=-1, yld= 0, rate=-1),
    "Metals":          dict(  liq= 1, oil= 1, inr= 0, yld=-1, rate=-1),
    "OMCs":            dict(  liq= 0, oil=-2, inr=-2, yld= 0, rate= 0),
    "Real Estate":     dict(  liq= 2, oil=-1, inr= 0, yld=-2, rate=-2),
    "Auto":            dict(  liq= 1, oil=-2, inr=-1, yld=-1, rate=-1),
    "Capital Goods":   dict(  liq= 1, oil=-1, inr= 0, yld=-1, rate=-1),
}

MACRO_LABELS = {
    "liq":  "Liquidity",
    "oil":  "Oil Price",
    "inr":  "INR Weakness",
    "yld":  "Bond Yield",
    "rate": "Rate Hike Risk",
}

VIEW_MAP = {
    2:  ("Strongly Positive", "#00e5a0"),
    1:  ("Positive",          "#4dd9ac"),
    0:  ("Neutral",           "#f0c040"),
    -1: ("Negative",          "#ff7b5e"),
    -2: ("Strongly Negative", "#ff2b2b"),
}


@dataclass
class SectorResult:
    sector_scores: pd.DataFrame   # sector × macro_factor sensitivity
    sector_outlook: pd.DataFrame  # aggregated view per sector
    top_picks: list[str]
    avoid_list: list[str]
    narrative: str


def _macro_direction(
    liquidity_score: float,   # 0–100
    brent: float,             # USD/bbl
    inr_stress: float,        # 0–100
    india_10y: float,         # %
    rate_hike_prob: float,    # 0–100
) -> dict:
    """
    Convert macro scores to directional signals for each factor.
    Returns dict of factor → actual_direction multiplier (-1 to +1)
    """
    # Liquidity: >60 = positive, <40 = negative
    liq_dir  = (liquidity_score - 50) / 50     # -1 to +1

    # Oil: >$90 = negative (India is importer)
    oil_dir  = -(brent - 80) / 20              # >80 = negative, clipped
    oil_dir  = max(-1.0, min(1.0, oil_dir))

    # INR weakness: high stress = INR weak
    inr_dir  = (inr_stress - 50) / 50          # high stress = positive INR-weak factor

    # Bond yield: >7.3% = negative for yield-sensitive
    yld_dir  = (india_10y - 7.0) / 0.6
    yld_dir  = max(-1.0, min(1.0, yld_dir))

    # Rate hike: >60 = negative for rate-sensitives
    rate_dir = (rate_hike_prob - 40) / 40
    rate_dir = max(-1.0, min(1.0, rate_dir))

    return {"liq": liq_dir, "oil": oil_dir, "inr": inr_dir, "yld": yld_dir, "rate": rate_dir}


def _sector_score(sensitivities: dict, directions: dict) -> float:
    """Weighted dot product of sensitivity and macro direction."""
    score = 0.0
    weights = {"liq": 0.25, "oil": 0.20, "inr": 0.20, "yld": 0.20, "rate": 0.15}
    for factor, w in weights.items():
        score += sensitivities[factor] * directions[factor] * w
    return score   # range roughly -2 to +2


def _score_to_view(score: float) -> tuple[str, str]:
    if score >= 1.0:
        return VIEW_MAP[2]
    elif score >= 0.3:
        return VIEW_MAP[1]
    elif score >= -0.3:
        return VIEW_MAP[0]
    elif score >= -1.0:
        return VIEW_MAP[-1]
    else:
        return VIEW_MAP[-2]


def analyse_sectors(
    liquidity_score: float,
    brent: float,
    inr_stress: float,
    india_10y: float,
    rate_hike_prob: float = 30.0,
) -> SectorResult:
    """
    Generate sector sensitivity analysis given current macro inputs.
    """
    directions = _macro_direction(liquidity_score, brent, inr_stress, india_10y, rate_hike_prob)

    rows = []
    for sector, sens in SECTOR_SENSITIVITY.items():
        sc = _sector_score(sens, directions)
        view, color = _score_to_view(sc)
        rows.append({
            "Sector":        sector,
            "Score":         round(sc, 2),
            "Macro View":    view,
            "Color":         color,
            "Liq Sens":      sens["liq"],
            "Oil Sens":      sens["oil"],
            "INR Sens":      sens["inr"],
            "Yield Sens":    sens["yld"],
            "Rate Sens":     sens["rate"],
        })

    outlook_df = pd.DataFrame(rows).sort_values("Score", ascending=False).reset_index(drop=True)

    # Raw sensitivity heatmap df
    sens_rows = []
    for sector, sens in SECTOR_SENSITIVITY.items():
        sens_rows.append({"Sector": sector, **{MACRO_LABELS[k]: v for k, v in sens.items()}})
    sens_df = pd.DataFrame(sens_rows).set_index("Sector")

    top_picks = list(outlook_df[outlook_df["Score"] >= 0.3]["Sector"])[:3]
    avoid_list = list(outlook_df[outlook_df["Score"] <= -0.3]["Sector"])[:3]

    # Narrative
    dir_summary = []
    if directions["liq"] > 0.3:   dir_summary.append("supportive domestic liquidity")
    if directions["liq"] < -0.3:  dir_summary.append("tightening liquidity")
    if directions["oil"] < -0.3:  dir_summary.append("elevated oil prices")
    if directions["inr"] > 0.3:   dir_summary.append("INR under pressure")
    if directions["yld"] > 0.3:   dir_summary.append("rising bond yields")
    if directions["rate"] > 0.3:  dir_summary.append("rate hike risk")

    cond_str = ", ".join(dir_summary) if dir_summary else "balanced macro conditions"
    narrative = (
        f"Given {cond_str}, sector rotation favours "
        f"{', '.join(top_picks) if top_picks else 'broad defensives'}. "
        f"{'Avoid or underweight: ' + ', '.join(avoid_list) + '.' if avoid_list else ''}"
    )

    return SectorResult(
        sector_scores  = sens_df,
        sector_outlook = outlook_df,
        top_picks      = top_picks,
        avoid_list     = avoid_list,
        narrative      = narrative,
    )
# =====================================================
# STREAMLIT APP COMPATIBILITY WRAPPER
# =====================================================

def sector_sensitivity_model(
    liquidity_score,
    brent,
    inr_stress,
    india_10y,
    rate_hike_prob=30.0,
):
    """
    Wrapper for app.py compatibility.
    """

    return analyse_sectors(
        liquidity_score=liquidity_score,
        brent=brent,
        inr_stress=inr_stress,
        india_10y=india_10y,
        rate_hike_prob=rate_hike_prob,
    )