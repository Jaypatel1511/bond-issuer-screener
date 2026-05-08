"""Full feasibility analysis, gap-to-eligibility, and peer comparison."""

from typing import Dict, Any, List

from bondscreener.data.schema import CDFIProfile, BondIssuance, BGP_THRESHOLDS
from bondscreener.eligibility.checker import comprehensive_eligibility_check
from bondscreener.capacity.analyzer import compute_capacity_score, estimate_bond_capacity


def issuance_feasibility(
    profile: CDFIProfile,
    issuance: BondIssuance,
) -> Dict[str, Any]:
    """Perform a full BGP issuance feasibility analysis.

    Combines eligibility, capacity scoring, and deployment feasibility.

    Args:
        profile: CDFI profile.
        issuance: Proposed bond issuance.

    Returns:
        Dict with:
        - 'eligibility': EligibilityResult.
        - 'capacity': CapacityScore.
        - 'bond_capacity': estimate_bond_capacity result.
        - 'deployment_feasibility': whether pace is achievable.
        - 'overall_feasibility': 'feasible', 'conditional', or 'not_feasible'.
        - 'summary_notes': List of key findings.
    """
    eligibility = comprehensive_eligibility_check(profile, issuance)
    capacity = compute_capacity_score(profile)
    bond_cap = estimate_bond_capacity(profile)

    # Deployment feasibility: can they lend out proceeds at stated pace?
    avg_annual_orig = profile.total_lending_volume_5yr / 5.0
    deployment_ratio = issuance.expected_lending_pace / avg_annual_orig if avg_annual_orig else 0.0
    deployment_ok = deployment_ratio <= 2.0  # pace <= 2x historical average is achievable

    # Size vs capacity
    size_within_capacity = issuance.proposed_amount <= bond_cap["recommended_max"]

    notes: List[str] = []

    if eligibility.is_eligible and capacity.tier in ("strong", "adequate") and deployment_ok:
        overall = "feasible"
        notes.append("CDFI meets all eligibility thresholds and has adequate capacity.")
    elif eligibility.is_eligible and not deployment_ok:
        overall = "conditional"
        notes.append(
            f"Eligible but proposed lending pace ({issuance.expected_lending_pace:,.0f}/yr) "
            f"is {deployment_ratio:.1f}x historical average — may need to reduce bond size."
        )
    elif eligibility.is_eligible and capacity.tier == "developing":
        overall = "conditional"
        notes.append("Eligible but capacity score suggests limited execution strength.")
    else:
        overall = "not_feasible"
        notes.append("Does not meet BGP eligibility requirements. See gap analysis.")

    if not size_within_capacity:
        notes.append(
            f"Proposed amount (${issuance.proposed_amount:,.0f}) exceeds estimated "
            f"capacity (${bond_cap['recommended_max']:,.0f}). Consider a smaller issuance."
        )

    return {
        "eligibility": eligibility,
        "capacity": capacity,
        "bond_capacity": bond_cap,
        "deployment_feasibility": deployment_ok,
        "deployment_ratio": deployment_ratio,
        "size_within_capacity": size_within_capacity,
        "overall_feasibility": overall,
        "summary_notes": notes,
    }


def gap_to_eligibility(profile: CDFIProfile, issuance: BondIssuance) -> Dict[str, Any]:
    """Quantify what the CDFI needs to close before qualifying for BGP.

    Args:
        profile: CDFI profile.
        issuance: Proposed bond issuance.

    Returns:
        Dict with per-dimension gaps, a prioritized action list,
        and an estimated timeline to eligibility.
    """
    eligibility = comprehensive_eligibility_check(profile, issuance)

    gaps: Dict[str, Any] = {}
    actions: List[str] = []
    max_years_to_close = 0.0

    if not eligibility.threshold_checks_dict.get("net_assets", {}).get("passed", True):
        gap_amt = eligibility.threshold_checks_dict["net_assets"]["gap"]
        gaps["net_assets"] = {
            "gap_dollars": gap_amt,
            "years_to_close_at_1pct_roaa": gap_amt / (profile.total_assets * 0.01)
            if profile.total_assets
            else None,
        }
        actions.append(f"Grow net assets by ${gap_amt:,.0f}")
        years = gaps["net_assets"]["years_to_close_at_1pct_roaa"] or 0
        max_years_to_close = max(max_years_to_close, years)

    if not eligibility.threshold_checks_dict.get("lending_volume_5yr", {}).get("passed", True):
        gap_vol = eligibility.threshold_checks_dict["lending_volume_5yr"]["gap"]
        gaps["lending_volume"] = {
            "gap_dollars": gap_vol,
            "additional_annual_originations_needed": gap_vol / 5.0,
        }
        actions.append(f"Increase annual originations by ${gap_vol / 5.0:,.0f}/yr")
        max_years_to_close = max(max_years_to_close, 3.0)

    if not eligibility.threshold_checks_dict.get("certification_years", {}).get("passed", True):
        gap_yrs = eligibility.threshold_checks_dict["certification_years"]["gap"]
        gaps["certification_years"] = {"years_remaining": gap_yrs}
        actions.append(f"Wait {gap_yrs:.1f} more year(s) for certification seasoning")
        max_years_to_close = max(max_years_to_close, gap_yrs)

    if not eligibility.threshold_checks_dict.get("npl_rate", {}).get("passed", True):
        gaps["npl_rate"] = {
            "excess": eligibility.threshold_checks_dict["npl_rate"]["gap"]
        }
        actions.append("Implement workout/loss mitigation plan to reduce NPLs")
        max_years_to_close = max(max_years_to_close, 2.0)

    if not eligibility.threshold_checks_dict.get("audit_status", {}).get("passed", True):
        gaps["audit"] = {"issue": profile.audit_status}
        actions.append("Resolve audit qualification; obtain clean opinion")
        max_years_to_close = max(max_years_to_close, 1.5)

    return {
        "is_already_eligible": eligibility.is_eligible,
        "gaps": gaps,
        "prioritized_actions": actions,
        "estimated_years_to_eligibility": round(max_years_to_close, 1),
        "gap_count": len(gaps),
    }


def peer_comparison(
    profile: CDFIProfile,
    peers: List[CDFIProfile],
) -> Dict[str, Any]:
    """Compare a CDFI's BGP readiness metrics against a peer group.

    Args:
        profile: CDFI to evaluate.
        peers: List of peer CDFIs (e.g. similar-sized BGP issuers).

    Returns:
        Dict with per-metric percentile ranks and overall peer standing.
    """
    from bondscreener.capacity.analyzer import lending_capacity_score, portfolio_quality_score, governance_score

    all_profiles = [profile] + peers
    metrics = {
        "net_assets": [p.net_assets for p in all_profiles],
        "total_lending_volume_5yr": [p.total_lending_volume_5yr for p in all_profiles],
        "npl_rate": [p.npl_rate for p in all_profiles],
        "charge_off_rate": [p.charge_off_rate for p in all_profiles],
        "lending_capacity_score": [lending_capacity_score(p) for p in all_profiles],
        "portfolio_quality_score": [portfolio_quality_score(p) for p in all_profiles],
        "governance_score": [governance_score(p) for p in all_profiles],
    }

    ranks: Dict[str, Any] = {}
    for metric, values in metrics.items():
        subject_val = values[0]
        sorted_vals = sorted(values)
        # Lower NPL/charge-off is better
        if metric in ("npl_rate", "charge_off_rate"):
            rank = sorted_vals.index(subject_val)
            percentile = (1.0 - rank / len(sorted_vals)) * 100
        else:
            rank = sorted_vals.index(subject_val)
            percentile = (rank / len(sorted_vals)) * 100
        ranks[metric] = {
            "value": subject_val,
            "peer_median": sorted(values)[len(values) // 2],
            "peer_rank": rank + 1,
            "percentile": round(percentile, 1),
        }

    overall_percentile = sum(r["percentile"] for r in ranks.values()) / len(ranks)
    standing = (
        "top_quartile" if overall_percentile >= 75
        else "above_median" if overall_percentile >= 50
        else "below_median"
    )

    return {
        "metric_ranks": ranks,
        "overall_percentile": round(overall_percentile, 1),
        "peer_standing": standing,
        "peer_count": len(peers),
    }
