"""BGP capacity scoring and maximum issuance estimation."""

from typing import Dict, Any

from bondscreener.data.schema import CDFIProfile, CapacityScore, BGP_THRESHOLDS, TIER_DEFINITIONS


def lending_capacity_score(profile: CDFIProfile) -> float:
    """Score lending capacity on a 0-100 scale.

    Factors: net assets relative to minimum, 5-yr volume relative to minimum,
    total assets (scale proxy), years certified.

    Args:
        profile: CDFI profile.

    Returns:
        Score 0-100.
    """
    score = 0.0

    # Net asset headroom (max 30 pts)
    na_ratio = profile.net_assets / BGP_THRESHOLDS["min_net_assets"]
    score += min(30.0, na_ratio * 10.0)

    # Lending volume headroom (max 40 pts)
    vol_ratio = profile.total_lending_volume_5yr / BGP_THRESHOLDS["min_lending_volume_5yr"]
    score += min(40.0, vol_ratio * 15.0)

    # Total asset scale (max 20 pts)
    # $50M is entry level, $500M is well-established
    scale_pts = (profile.total_assets - 50_000_000) / (500_000_000 - 50_000_000) * 20.0
    score += max(0.0, min(20.0, scale_pts))

    # Years certified (max 10 pts)
    cert_pts = min(10.0, (profile.years_certified / 10.0) * 10.0)
    score += cert_pts

    return min(100.0, max(0.0, score))


def portfolio_quality_score(profile: CDFIProfile) -> float:
    """Score portfolio quality on a 0-100 scale.

    Lower NPL, lower charge-offs, and lower concentration earn higher scores.

    Args:
        profile: CDFI profile.

    Returns:
        Score 0-100.
    """
    score = 100.0

    # NPL deductions (max -40)
    npl_penalty = (profile.npl_rate / BGP_THRESHOLDS["max_npl_rate"]) * 40.0
    score -= min(40.0, npl_penalty)

    # Charge-off deductions (max -35)
    co_penalty = (profile.charge_off_rate / BGP_THRESHOLDS["max_charge_off_rate"]) * 35.0
    score -= min(35.0, co_penalty)

    # Concentration deductions (max -25)
    conc_penalty = (
        profile.single_borrower_concentration
        / BGP_THRESHOLDS["max_concentration_single_borrower"]
    ) * 25.0
    score -= min(25.0, conc_penalty)

    return max(0.0, score)


def governance_score(profile: CDFIProfile) -> float:
    """Score governance quality on a 0-100 scale.

    Factors: audit status, board independence, federal regulation.

    Args:
        profile: CDFI profile.

    Returns:
        Score 0-100.
    """
    score = 0.0

    # Audit status (max 50 pts)
    audit_scores = {"clean": 50.0, "not_required": 30.0, "qualified": 15.0, "adverse": 0.0}
    score += audit_scores.get(profile.audit_status, 0.0)

    # Board independence (max 30 pts)
    gov_scores = {"independent_board": 30.0, "other": 10.0, "controlled_entity": 0.0}
    score += gov_scores.get(profile.governance_structure, 0.0)

    # Federal regulation (max 20 pts; bonus, not required)
    federal_regulators = {"OCC", "FDIC", "FRB", "NCUA"}
    if profile.regulator.upper() in federal_regulators:
        score += 20.0
    else:
        score += 10.0  # state-regulated still earns partial credit

    return min(100.0, score)


def estimate_bond_capacity(profile: CDFIProfile) -> Dict[str, Any]:
    """Estimate the maximum BGP bond amount a CDFI can support.

    Methodology: the CDFI Fund expects the bond proceeds to be fully deployed
    within 12 months and the portfolio to remain within concentration limits.
    The theoretical max is capped at the lesser of:
    - 10× net assets (leverage-based)
    - 5× annual average originations (deployment-based)
    - BGP program maximum ($1B)

    Args:
        profile: CDFI profile.

    Returns:
        Dict with:
        - 'leverage_based_max': 10× net assets.
        - 'deployment_based_max': 5× annual average originations.
        - 'recommended_max': min of the two, capped at BGP max.
        - 'meets_minimum': True if recommended_max >= BGP min bond size.
        - 'rationale': Binding constraint description.
    """
    leverage_max = profile.net_assets * 10.0
    avg_annual_originations = profile.total_lending_volume_5yr / 5.0
    deployment_max = avg_annual_originations * 5.0

    recommended = min(leverage_max, deployment_max, BGP_THRESHOLDS["max_bond_size"])
    recommended = max(recommended, 0.0)

    if leverage_max <= deployment_max:
        rationale = f"Constrained by leverage (net assets × 10 = ${leverage_max:,.0f})"
    else:
        rationale = f"Constrained by deployment pace (avg originations × 5 = ${deployment_max:,.0f})"

    return {
        "leverage_based_max": leverage_max,
        "deployment_based_max": deployment_max,
        "recommended_max": recommended,
        "meets_minimum": recommended >= BGP_THRESHOLDS["min_bond_size"],
        "rationale": rationale,
        "bgp_minimum": BGP_THRESHOLDS["min_bond_size"],
    }


def compute_capacity_score(profile: CDFIProfile) -> CapacityScore:
    """Compute the composite BGP capacity score.

    Weights: lending capacity 40%, portfolio quality 35%, governance 25%.

    Args:
        profile: CDFI profile.

    Returns:
        CapacityScore with sub-scores, composite, and tier.
    """
    lc = lending_capacity_score(profile)
    pq = portfolio_quality_score(profile)
    gs = governance_score(profile)

    overall = 0.40 * lc + 0.35 * pq + 0.25 * gs

    if overall >= TIER_DEFINITIONS["strong"]["min_overall_score"]:
        tier = "strong"
    elif overall >= TIER_DEFINITIONS["adequate"]["min_overall_score"]:
        tier = "adequate"
    else:
        tier = "developing"

    return CapacityScore(
        lending_capacity_score=lc,
        portfolio_quality_score=pq,
        governance_score=gs,
        overall_score=overall,
        tier=tier,
    )
