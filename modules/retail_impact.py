"""
retail_impact.py
----------------
Simulates how macro liquidity and INR stress translate to retail-level impacts:
  - EMI sensitivity (floating rate loan)
  - Inflation sensitivity from import costs
  - SIP/equity liquidity benefit estimation
  - Purchasing power impact
"""

from dataclasses import dataclass
import numpy as np


@dataclass
class RetailImpact:
    emi_change_pct: float        # % change in EMI vs baseline
    emi_change_abs: float        # Absolute ₹ change per month
    inflation_sensitivity: str   # Low / Moderate / High
    inflation_basis_pts: float   # Implied additional inflation (bps)
    purchasing_power_impact: float  # % purchasing power erosion
    sip_liquidity_benefit: str   # qualitative
    import_cost_delta_pct: float # % change in import-linked costs
    narrative: str


# ── Repo rate proxy from liquidity score ────────────────────────────────────
def _implied_rate_shift(liquidity_score: float, inr_stress_score: float) -> float:
    """
    Estimate basis-point shift in effective lending rates.
    High liquidity → rate cut pressure (negative shift).
    High INR stress → rate hike pressure (positive shift).
    Net is capped between -100 bps and +150 bps.
    """
    liq_effect = -(liquidity_score - 50) * 1.0    # 50 = neutral; surplus → negative
    stress_effect = (inr_stress_score - 40) * 0.8
    net_bps = liq_effect + stress_effect
    return float(np.clip(net_bps, -100, 150))


def _emi_impact(loan_amount: float, rate_shift_bps: float, tenure_months: int = 240) -> tuple[float, float]:
    """
    Estimate EMI change from a rate shift.
    Uses standard reducing-balance formula with a 9.5% base floating rate.
    """
    base_rate = 9.5 / 100 / 12           # monthly rate
    new_rate = base_rate + (rate_shift_bps / 10_000) / 12

    def emi(p, r, n):
        if r == 0:
            return p / n
        return p * r * (1 + r) ** n / ((1 + r) ** n - 1)

    base_emi = emi(loan_amount, base_rate, tenure_months)
    new_emi  = emi(loan_amount, new_rate,  tenure_months)
    pct_change = (new_emi - base_emi) / base_emi * 100
    return round(pct_change, 2), round(new_emi - base_emi, 0)


def _inflation_impact(inr_stress_score: float, import_exposure_pct: float) -> tuple[float, str]:
    """
    Estimate additional inflation in basis points from INR stress and import exposure.
    Rule of thumb: every 1% INR depreciation → ~30bps CPI (for India).
    """
    implied_depreciation_pct = max(0, (inr_stress_score - 40) * 0.12)
    import_multiplier = import_exposure_pct / 100
    bps = implied_depreciation_pct * 30 * import_multiplier * 2
    if bps < 20:
        sensitivity = "Low"
    elif bps < 60:
        sensitivity = "Moderate"
    else:
        sensitivity = "High"
    return round(bps, 1), sensitivity


def _sip_benefit(liquidity_score: float) -> str:
    """Map liquidity score to a qualitative equity liquidity benefit for SIP investors."""
    if liquidity_score >= 70:
        return "Strong — surplus liquidity may support equity inflows and market breadth."
    elif liquidity_score >= 45:
        return "Moderate — balanced conditions; SIP compounding not disrupted."
    else:
        return "Weak — tight liquidity may dampen equity demand; stay disciplined."


def _purchasing_power(inr_stress_score: float, inflation_bps: float) -> float:
    """Estimate annualised purchasing power erosion (%)."""
    base_inflation = 4.5   # RBI target midpoint
    additional = inflation_bps / 100
    total_inflation = base_inflation + additional
    real_rate = 6.5 - total_inflation   # typical savings rate
    erosion = max(0.0, additional + max(0, -real_rate * 0.3))
    return round(erosion, 2)


def calculate_retail_impact(
    loan_amount: float,
    sip_amount: float,
    import_exposure_pct: float,
    liquidity_score: float,
    inr_stress_score: float,
) -> RetailImpact:
    """
    Full retail impact simulation.

    Parameters
    ----------
    loan_amount         : Outstanding home/auto/personal loan (₹)
    sip_amount          : Monthly SIP amount (₹)
    import_exposure_pct : % of personal spending on imported goods
    liquidity_score     : 0–100 from liquidity_engine
    inr_stress_score    : 0–100 from inr_stress
    """
    rate_shift = _implied_rate_shift(liquidity_score, inr_stress_score)
    emi_pct, emi_abs = _emi_impact(loan_amount, rate_shift)
    inflation_bps, inf_sensitivity = _inflation_impact(inr_stress_score, import_exposure_pct)
    sip_benefit = _sip_benefit(liquidity_score)
    pp_impact = _purchasing_power(inr_stress_score, inflation_bps)
    import_cost_delta = max(0, (inr_stress_score - 40) * 0.12)

    # Build narrative
    if rate_shift < -25:
        rate_msg = f"Surplus liquidity implies ~{abs(rate_shift):.0f}bps rate-cut pressure — EMI relief likely."
    elif rate_shift > 25:
        rate_msg = f"Tight liquidity and INR stress imply ~{rate_shift:.0f}bps tightening — EMI burden rising."
    else:
        rate_msg = "Rates broadly stable; EMI trajectory neutral."

    narrative = (
        f"{rate_msg} "
        f"Import-linked inflation sensitivity is {inf_sensitivity.lower()} (~{inflation_bps:.0f}bps above baseline). "
        f"SIP equity outlook: {sip_benefit.split('—')[0].strip()}."
    )

    return RetailImpact(
        emi_change_pct=emi_pct,
        emi_change_abs=emi_abs,
        inflation_sensitivity=inf_sensitivity,
        inflation_basis_pts=inflation_bps,
        purchasing_power_impact=pp_impact,
        sip_liquidity_benefit=sip_benefit,
        import_cost_delta_pct=round(import_cost_delta, 2),
        narrative=narrative,
    )
