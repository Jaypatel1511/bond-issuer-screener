"""Data structures and constants for the CDFI Bond Guarantee Program screener."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any


@dataclass
class CDFIProfile:
    """Profile of a CDFI applying for the Bond Guarantee Program.

    Attributes:
        name: Legal name of the CDFI.
        certification_date: CDFI Fund certification date (YYYY-MM-DD string).
        total_assets: Total assets in dollars (most recent audited).
        net_assets: Net assets / equity in dollars.
        total_lending_volume_5yr: Total originations over prior 5 years.
        sectors_served: List of sectors the CDFI lends into.
        geographic_areas: List of states or regions served.
        regulator: Primary federal or state regulator (e.g. 'OCC', 'NCUA', 'state').
        audit_status: 'clean', 'qualified', 'adverse', or 'not_required'.
        governance_structure: 'independent_board', 'controlled_entity', or 'other'.
        npl_rate: Non-performing loan rate as decimal (optional).
        charge_off_rate: Annual net charge-off rate as decimal (optional).
        single_borrower_concentration: Largest single borrower as pct of portfolio (optional).
    """

    name: str
    certification_date: str
    total_assets: float
    net_assets: float
    total_lending_volume_5yr: float
    sectors_served: List[str]
    geographic_areas: List[str]
    regulator: str
    audit_status: str
    governance_structure: str
    npl_rate: float = 0.05
    charge_off_rate: float = 0.02
    single_borrower_concentration: float = 0.08

    def __post_init__(self) -> None:
        if self.total_assets <= 0:
            raise ValueError("total_assets must be positive")
        if self.net_assets <= 0:
            raise ValueError("net_assets must be positive")
        if self.net_assets > self.total_assets:
            raise ValueError("net_assets cannot exceed total_assets")
        valid_audit = {"clean", "qualified", "adverse", "not_required"}
        if self.audit_status not in valid_audit:
            raise ValueError(f"audit_status must be one of {valid_audit}")
        valid_gov = {"independent_board", "controlled_entity", "other"}
        if self.governance_structure not in valid_gov:
            raise ValueError(f"governance_structure must be one of {valid_gov}")

    @property
    def leverage_ratio(self) -> float:
        """Net assets divided by total assets."""
        return self.net_assets / self.total_assets

    @property
    def years_certified(self) -> float:
        """Approximate years since CDFI certification (calendar years)."""
        from datetime import date
        try:
            cert_year = int(self.certification_date[:4])
            return date.today().year - cert_year
        except (ValueError, IndexError):
            return 0.0


@dataclass
class BondIssuance:
    """Proposed BGP bond issuance.

    Attributes:
        proposed_amount: Dollar amount of bond to be issued.
        term_years: Bond term in years (BGP allows up to 30).
        intended_use: Description of how proceeds will be deployed.
        expected_lending_pace: Annual lending volume from proceeds (dollars).
        projected_portfolio_composition: Sector breakdown as {sector: pct} dict.
    """

    proposed_amount: float
    term_years: int
    intended_use: str
    expected_lending_pace: float
    projected_portfolio_composition: Dict[str, float]

    def __post_init__(self) -> None:
        if self.proposed_amount <= 0:
            raise ValueError("proposed_amount must be positive")
        if self.term_years <= 0 or self.term_years > 30:
            raise ValueError("term_years must be between 1 and 30")
        if self.proposed_amount < BGP_THRESHOLDS["min_bond_size"]:
            raise ValueError(
                f"proposed_amount must be >= ${BGP_THRESHOLDS['min_bond_size']:,.0f}"
            )
        total_pct = sum(self.projected_portfolio_composition.values())
        if abs(total_pct - 1.0) > 0.01:
            raise ValueError("projected_portfolio_composition must sum to 1.0")


@dataclass
class EligibilityResult:
    """Output of the BGP eligibility check.

    Attributes:
        is_eligible: True if all threshold checks pass.
        threshold_checks_dict: Per-check pass/fail with details.
        gap_analysis: For failed checks, what's needed to qualify.
        recommendations: Actionable steps to address gaps.
    """

    is_eligible: bool
    threshold_checks_dict: Dict[str, Any]
    gap_analysis: Dict[str, Any]
    recommendations: List[str]

    def summary(self) -> str:
        """Return a human-readable eligibility summary."""
        status = "ELIGIBLE" if self.is_eligible else "NOT ELIGIBLE"
        lines = [
            f"BGP Eligibility: {status}",
            "=" * 45,
            "Threshold Checks:",
        ]
        for check, detail in self.threshold_checks_dict.items():
            passed = detail.get("passed", False)
            icon = "PASS" if passed else "FAIL"
            lines.append(f"  [{icon}] {check}")
            if not passed and "gap" in detail:
                lines.append(f"        Gap: {detail['gap']}")
        if self.recommendations:
            lines += ["", "Recommendations:"]
            for rec in self.recommendations:
                lines.append(f"  - {rec}")
        return "\n".join(lines)


@dataclass
class CapacityScore:
    """Composite capacity score for a CDFI's BGP readiness.

    Attributes:
        lending_capacity_score: 0-100 score based on asset size and lending volume.
        portfolio_quality_score: 0-100 score based on NPL, charge-off, concentration.
        governance_score: 0-100 score based on audit, board independence, regulator.
        overall_score: Weighted composite of the three sub-scores.
        tier: 'strong', 'adequate', or 'developing'.
    """

    lending_capacity_score: float
    portfolio_quality_score: float
    governance_score: float
    overall_score: float
    tier: str

    def summary(self) -> str:
        """Return a human-readable capacity score summary."""
        return (
            f"BGP Capacity Score: {self.overall_score:.1f}/100 [{self.tier.upper()}]\n"
            f"  Lending Capacity : {self.lending_capacity_score:.1f}\n"
            f"  Portfolio Quality: {self.portfolio_quality_score:.1f}\n"
            f"  Governance       : {self.governance_score:.1f}"
        )


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

BGP_THRESHOLDS: Dict[str, Any] = {
    "min_net_assets": 2_000_000,
    "min_lending_volume_5yr": 200_000_000,
    "min_certification_years": 3,
    "max_concentration_single_borrower": 0.10,
    "max_npl_rate": 0.15,
    "max_charge_off_rate": 0.05,
    "min_leverage_ratio": 0.05,
    "min_bond_size": 100_000_000,
    "max_bond_size": 1_000_000_000,
}
"""Official BGP threshold values (calibrated to CDFI Fund program requirements)."""

TIER_DEFINITIONS: Dict[str, Dict[str, Any]] = {
    "strong": {
        "min_overall_score": 75,
        "description": "Well-positioned for BGP issuance; likely to receive favorable terms.",
    },
    "adequate": {
        "min_overall_score": 50,
        "description": "Meets minimum requirements; may need to address specific gaps.",
    },
    "developing": {
        "min_overall_score": 0,
        "description": "Significant capacity building needed before BGP issuance.",
    },
}
"""Tier definitions for BGP capacity scoring."""
