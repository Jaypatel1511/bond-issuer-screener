"""BGP eligibility threshold checking functions."""

from typing import Dict, Any, List

from bondscreener.data.schema import CDFIProfile, BondIssuance, EligibilityResult, BGP_THRESHOLDS


def check_basic_eligibility(profile: CDFIProfile) -> Dict[str, Any]:
    """Check whether the CDFI meets BGP minimum quantitative thresholds.

    Checks: net assets, 5-year lending volume, years certified.

    Args:
        profile: CDFI profile to evaluate.

    Returns:
        Dict with 'passed' bool and per-check details.
    """
    checks: Dict[str, Any] = {}

    # Net assets threshold
    net_asset_ok = profile.net_assets >= BGP_THRESHOLDS["min_net_assets"]
    checks["net_assets"] = {
        "passed": net_asset_ok,
        "actual": profile.net_assets,
        "threshold": BGP_THRESHOLDS["min_net_assets"],
        "gap": max(0.0, BGP_THRESHOLDS["min_net_assets"] - profile.net_assets),
    }

    # Lending volume threshold
    volume_ok = profile.total_lending_volume_5yr >= BGP_THRESHOLDS["min_lending_volume_5yr"]
    checks["lending_volume_5yr"] = {
        "passed": volume_ok,
        "actual": profile.total_lending_volume_5yr,
        "threshold": BGP_THRESHOLDS["min_lending_volume_5yr"],
        "gap": max(0.0, BGP_THRESHOLDS["min_lending_volume_5yr"] - profile.total_lending_volume_5yr),
    }

    # Certification years threshold
    years_ok = profile.years_certified >= BGP_THRESHOLDS["min_certification_years"]
    checks["certification_years"] = {
        "passed": years_ok,
        "actual": profile.years_certified,
        "threshold": BGP_THRESHOLDS["min_certification_years"],
        "gap": max(0.0, BGP_THRESHOLDS["min_certification_years"] - profile.years_certified),
    }

    # Leverage ratio (net assets / total assets)
    leverage_ok = profile.leverage_ratio >= BGP_THRESHOLDS["min_leverage_ratio"]
    checks["leverage_ratio"] = {
        "passed": leverage_ok,
        "actual": profile.leverage_ratio,
        "threshold": BGP_THRESHOLDS["min_leverage_ratio"],
        "gap": max(0.0, BGP_THRESHOLDS["min_leverage_ratio"] - profile.leverage_ratio),
    }

    checks["overall_passed"] = all(v["passed"] for k, v in checks.items() if k != "overall_passed")
    return checks


def check_portfolio_quality(profile: CDFIProfile) -> Dict[str, Any]:
    """Check portfolio quality metrics against BGP thresholds.

    Checks: NPL rate, charge-off rate, single-borrower concentration.

    Args:
        profile: CDFI profile to evaluate.

    Returns:
        Dict with 'overall_passed' bool and per-metric details.
    """
    checks: Dict[str, Any] = {}

    npl_ok = profile.npl_rate <= BGP_THRESHOLDS["max_npl_rate"]
    checks["npl_rate"] = {
        "passed": npl_ok,
        "actual": profile.npl_rate,
        "threshold": BGP_THRESHOLDS["max_npl_rate"],
        "gap": max(0.0, profile.npl_rate - BGP_THRESHOLDS["max_npl_rate"]),
    }

    co_ok = profile.charge_off_rate <= BGP_THRESHOLDS["max_charge_off_rate"]
    checks["charge_off_rate"] = {
        "passed": co_ok,
        "actual": profile.charge_off_rate,
        "threshold": BGP_THRESHOLDS["max_charge_off_rate"],
        "gap": max(0.0, profile.charge_off_rate - BGP_THRESHOLDS["max_charge_off_rate"]),
    }

    conc_ok = profile.single_borrower_concentration <= BGP_THRESHOLDS["max_concentration_single_borrower"]
    checks["single_borrower_concentration"] = {
        "passed": conc_ok,
        "actual": profile.single_borrower_concentration,
        "threshold": BGP_THRESHOLDS["max_concentration_single_borrower"],
        "gap": max(0.0, profile.single_borrower_concentration - BGP_THRESHOLDS["max_concentration_single_borrower"]),
    }

    checks["overall_passed"] = all(v["passed"] for k, v in checks.items() if k != "overall_passed")
    return checks


def check_governance(profile: CDFIProfile) -> Dict[str, Any]:
    """Check governance indicators for BGP eligibility.

    Checks: audit status (must be clean), board independence, regulator.

    Args:
        profile: CDFI profile to evaluate.

    Returns:
        Dict with per-indicator pass/fail details.
    """
    checks: Dict[str, Any] = {}

    audit_ok = profile.audit_status == "clean"
    checks["audit_status"] = {
        "passed": audit_ok,
        "actual": profile.audit_status,
        "required": "clean",
        "gap": None if audit_ok else "Must resolve audit qualification before BGP application",
    }

    gov_ok = profile.governance_structure == "independent_board"
    checks["governance_structure"] = {
        "passed": gov_ok,
        "actual": profile.governance_structure,
        "required": "independent_board",
        "gap": None if gov_ok else "Majority-independent board required",
    }

    # Federal regulated entities receive a slight favorability (not a hard block)
    federal_regulators = {"OCC", "FDIC", "FRB", "NCUA"}
    is_federally_regulated = profile.regulator.upper() in federal_regulators
    checks["federal_regulation"] = {
        "passed": True,  # Not a hard block; state-regulated CDFIs can still qualify
        "actual": profile.regulator,
        "is_federally_regulated": is_federally_regulated,
        "note": "Federal regulation preferred but not required",
    }

    checks["overall_passed"] = all(
        v["passed"] for k, v in checks.items() if k != "overall_passed"
    )
    return checks


def comprehensive_eligibility_check(
    profile: CDFIProfile,
    issuance: BondIssuance,
) -> EligibilityResult:
    """Perform the full BGP eligibility assessment.

    Combines basic eligibility, portfolio quality, and governance checks
    into a single EligibilityResult with gap analysis and recommendations.

    Args:
        profile: CDFI profile.
        issuance: Proposed bond issuance.

    Returns:
        EligibilityResult with overall determination and detailed findings.
    """
    basic = check_basic_eligibility(profile)
    quality = check_portfolio_quality(profile)
    gov = check_governance(profile)

    # Bond size check
    size_ok = (
        BGP_THRESHOLDS["min_bond_size"]
        <= issuance.proposed_amount
        <= BGP_THRESHOLDS["max_bond_size"]
    )

    all_checks: Dict[str, Any] = {}
    # Flatten
    for k, v in basic.items():
        if k != "overall_passed":
            all_checks[k] = v
    for k, v in quality.items():
        if k != "overall_passed":
            all_checks[k] = v
    for k, v in gov.items():
        if k != "overall_passed":
            all_checks[k] = v
    all_checks["bond_size"] = {
        "passed": size_ok,
        "actual": issuance.proposed_amount,
        "min": BGP_THRESHOLDS["min_bond_size"],
        "max": BGP_THRESHOLDS["max_bond_size"],
    }

    is_eligible = (
        basic["overall_passed"]
        and quality["overall_passed"]
        and gov["overall_passed"]
        and size_ok
    )

    # Gap analysis
    gap_analysis: Dict[str, Any] = {
        k: v for k, v in all_checks.items() if not v.get("passed", True)
    }

    # Build recommendations
    recommendations: List[str] = []
    if not basic["net_assets"]["passed"]:
        gap = basic["net_assets"]["gap"]
        recommendations.append(
            f"Grow net assets by ${gap:,.0f} to meet the $2M minimum threshold."
        )
    if not basic["lending_volume_5yr"]["passed"]:
        gap = basic["lending_volume_5yr"]["gap"]
        recommendations.append(
            f"Increase 5-year lending volume by ${gap:,.0f} to reach $200M minimum."
        )
    if not basic["certification_years"]["passed"]:
        gap = basic["certification_years"]["gap"]
        recommendations.append(
            f"CDFI must be certified for at least {BGP_THRESHOLDS['min_certification_years']} years "
            f"({gap:.1f} more year(s) needed)."
        )
    if not quality["npl_rate"]["passed"]:
        recommendations.append(
            f"Reduce NPL rate from {profile.npl_rate:.1%} to below "
            f"{BGP_THRESHOLDS['max_npl_rate']:.1%}."
        )
    if not quality["charge_off_rate"]["passed"]:
        recommendations.append(
            f"Reduce charge-off rate from {profile.charge_off_rate:.1%} to below "
            f"{BGP_THRESHOLDS['max_charge_off_rate']:.1%}."
        )
    if not quality["single_borrower_concentration"]["passed"]:
        recommendations.append(
            f"Reduce single-borrower concentration from "
            f"{profile.single_borrower_concentration:.1%} to below "
            f"{BGP_THRESHOLDS['max_concentration_single_borrower']:.1%}."
        )
    if not gov["audit_status"]["passed"]:
        recommendations.append("Obtain a clean audit opinion before BGP application.")
    if not gov["governance_structure"]["passed"]:
        recommendations.append("Restructure board to ensure majority-independent composition.")

    return EligibilityResult(
        is_eligible=is_eligible,
        threshold_checks_dict=all_checks,
        gap_analysis=gap_analysis,
        recommendations=recommendations,
    )
