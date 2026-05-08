"""
bond-issuer-screener: CDFI Bond Guarantee Program eligibility screener.

Net asset, lending volume, portfolio quality thresholds, and bond issuance
feasibility analysis for the CDFI Bond Guarantee Program (BGP).
"""

from bondscreener.data.schema import (
    CDFIProfile,
    BondIssuance,
    EligibilityResult,
    CapacityScore,
    BGP_THRESHOLDS,
    TIER_DEFINITIONS,
)
from bondscreener.eligibility.checker import (
    check_basic_eligibility,
    check_portfolio_quality,
    check_governance,
    comprehensive_eligibility_check,
)
from bondscreener.capacity.analyzer import (
    estimate_bond_capacity,
    lending_capacity_score,
    portfolio_quality_score,
    governance_score,
)
from bondscreener.analysis.feasibility import (
    issuance_feasibility,
    gap_to_eligibility,
    peer_comparison,
)
from bondscreener.analysis.reports import (
    generate_screening_report,
    eligibility_summary_table,
)

__version__ = "0.1.0"

__all__ = [
    # Data
    "CDFIProfile",
    "BondIssuance",
    "EligibilityResult",
    "CapacityScore",
    "BGP_THRESHOLDS",
    "TIER_DEFINITIONS",
    # Eligibility
    "check_basic_eligibility",
    "check_portfolio_quality",
    "check_governance",
    "comprehensive_eligibility_check",
    # Capacity
    "estimate_bond_capacity",
    "lending_capacity_score",
    "portfolio_quality_score",
    "governance_score",
    # Feasibility
    "issuance_feasibility",
    "gap_to_eligibility",
    "peer_comparison",
    # Reports
    "generate_screening_report",
    "eligibility_summary_table",
]
