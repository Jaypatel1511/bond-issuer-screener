"""BGP screening report generation."""

from typing import Dict, Any, List

from bondscreener.data.schema import CDFIProfile, BondIssuance
from bondscreener.eligibility.checker import comprehensive_eligibility_check
from bondscreener.capacity.analyzer import compute_capacity_score, estimate_bond_capacity


def generate_screening_report(
    profile: CDFIProfile,
    issuance: BondIssuance,
) -> str:
    """Generate a full Markdown BGP screening report.

    Args:
        profile: CDFI profile.
        issuance: Proposed bond issuance.

    Returns:
        Markdown-formatted string suitable for export or display.
    """
    eligibility = comprehensive_eligibility_check(profile, issuance)
    capacity = compute_capacity_score(profile)
    bond_cap = estimate_bond_capacity(profile)

    status = "ELIGIBLE" if eligibility.is_eligible else "NOT ELIGIBLE"
    lines = [
        f"# BGP Screening Report: {profile.name}",
        "",
        f"**Overall Status:** {status}",
        f"**Capacity Tier:** {capacity.tier.upper()} ({capacity.overall_score:.1f}/100)",
        f"**Proposed Bond:** ${issuance.proposed_amount:,.0f} over {issuance.term_years} years",
        f"**Intended Use:** {issuance.intended_use}",
        "",
        "---",
        "",
        "## Eligibility Threshold Checks",
        "",
        "| Check | Status | Actual | Threshold |",
        "|-------|--------|--------|-----------|",
    ]

    for check_name, detail in eligibility.threshold_checks_dict.items():
        passed = detail.get("passed", False)
        status_str = "PASS" if passed else "FAIL"
        actual = detail.get("actual", "—")
        threshold = detail.get("threshold", detail.get("required", "—"))
        if isinstance(actual, float) and actual < 10:
            actual = f"{actual:.2%}"
        elif isinstance(actual, float):
            actual = f"${actual:,.0f}"
        if isinstance(threshold, float) and threshold < 10:
            threshold = f"{threshold:.2%}"
        elif isinstance(threshold, float):
            threshold = f"${threshold:,.0f}"
        lines.append(f"| {check_name} | {status_str} | {actual} | {threshold} |")

    lines += [
        "",
        "## Capacity Scores",
        "",
        f"- **Lending Capacity:** {capacity.lending_capacity_score:.1f}/100",
        f"- **Portfolio Quality:** {capacity.portfolio_quality_score:.1f}/100",
        f"- **Governance:** {capacity.governance_score:.1f}/100",
        f"- **Overall:** {capacity.overall_score:.1f}/100 ({capacity.tier.upper()})",
        "",
        "## Bond Capacity Estimate",
        "",
        f"- Leverage-based maximum: ${bond_cap['leverage_based_max']:,.0f}",
        f"- Deployment-based maximum: ${bond_cap['deployment_based_max']:,.0f}",
        f"- **Recommended maximum: ${bond_cap['recommended_max']:,.0f}**",
        f"- Rationale: {bond_cap['rationale']}",
    ]

    if eligibility.recommendations:
        lines += [
            "",
            "## Recommendations",
            "",
        ]
        for rec in eligibility.recommendations:
            lines.append(f"- {rec}")

    lines += [
        "",
        "---",
        "",
        f"*Report generated for {profile.name}. "
        "This is a preliminary screening, not a guarantee of BGP award.*",
    ]

    return "\n".join(lines)


def eligibility_summary_table(
    profiles: List[CDFIProfile],
    issuances: List[BondIssuance],
) -> List[Dict[str, Any]]:
    """Produce a summary table row for each CDFI/issuance pair.

    Args:
        profiles: List of CDFI profiles.
        issuances: Corresponding proposed issuances.

    Returns:
        List of dicts with: name, is_eligible, capacity_tier, overall_score,
        proposed_amount, gap_count.
    """
    if len(profiles) != len(issuances):
        raise ValueError("profiles and issuances must have the same length")

    rows = []
    for profile, issuance in zip(profiles, issuances):
        eligibility = comprehensive_eligibility_check(profile, issuance)
        capacity = compute_capacity_score(profile)
        gap_count = sum(
            1
            for v in eligibility.threshold_checks_dict.values()
            if not v.get("passed", True)
        )
        rows.append(
            {
                "name": profile.name,
                "is_eligible": eligibility.is_eligible,
                "capacity_tier": capacity.tier,
                "overall_score": round(capacity.overall_score, 1),
                "proposed_amount": issuance.proposed_amount,
                "gap_count": gap_count,
            }
        )
    return rows
