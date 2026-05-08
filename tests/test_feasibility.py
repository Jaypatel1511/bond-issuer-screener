"""Tests for issuance feasibility, gap analysis, and peer comparison."""

import pytest
from bondscreener.analysis.feasibility import (
    issuance_feasibility,
    gap_to_eligibility,
    peer_comparison,
)


class TestIssuanceFeasibility:
    def test_keys_present(self, eligible_profile, standard_issuance):
        result = issuance_feasibility(eligible_profile, standard_issuance)
        for key in ("eligibility", "capacity", "bond_capacity", "overall_feasibility", "summary_notes"):
            assert key in result

    def test_eligible_feasible(self, eligible_profile, standard_issuance):
        result = issuance_feasibility(eligible_profile, standard_issuance)
        assert result["overall_feasibility"] in ("feasible", "conditional")

    def test_ineligible_not_feasible(self, ineligible_profile, standard_issuance):
        result = issuance_feasibility(ineligible_profile, standard_issuance)
        assert result["overall_feasibility"] == "not_feasible"

    def test_summary_notes_populated(self, eligible_profile, standard_issuance):
        result = issuance_feasibility(eligible_profile, standard_issuance)
        assert len(result["summary_notes"]) > 0

    def test_deployment_ratio_present(self, eligible_profile, standard_issuance):
        result = issuance_feasibility(eligible_profile, standard_issuance)
        assert "deployment_ratio" in result
        assert result["deployment_ratio"] > 0

    def test_oversized_issuance_flagged(self, eligible_profile):
        from bondscreener.data.schema import BondIssuance
        huge = BondIssuance(
            proposed_amount=900_000_000,
            term_years=30,
            intended_use="test",
            expected_lending_pace=500_000_000,
            projected_portfolio_composition={"small_business": 1.0},
        )
        result = issuance_feasibility(eligible_profile, huge)
        # Size exceeds capacity so flag appears in notes
        assert any("exceed" in n.lower() or "capac" in n.lower() for n in result["summary_notes"])


class TestGapToEligibility:
    def test_eligible_has_no_gaps(self, eligible_profile, standard_issuance):
        result = gap_to_eligibility(eligible_profile, standard_issuance)
        assert result["is_already_eligible"] is True
        assert result["gap_count"] == 0

    def test_ineligible_has_gaps(self, ineligible_profile, standard_issuance):
        result = gap_to_eligibility(ineligible_profile, standard_issuance)
        assert result["is_already_eligible"] is False
        assert result["gap_count"] > 0

    def test_prioritized_actions_present(self, ineligible_profile, standard_issuance):
        result = gap_to_eligibility(ineligible_profile, standard_issuance)
        assert len(result["prioritized_actions"]) > 0

    def test_estimated_years_non_negative(self, ineligible_profile, standard_issuance):
        result = gap_to_eligibility(ineligible_profile, standard_issuance)
        assert result["estimated_years_to_eligibility"] >= 0


class TestPeerComparison:
    def test_keys_present(self, eligible_profile, borderline_profile):
        result = peer_comparison(eligible_profile, [borderline_profile])
        for key in ("metric_ranks", "overall_percentile", "peer_standing", "peer_count"):
            assert key in result

    def test_peer_count(self, eligible_profile, ineligible_profile, borderline_profile):
        result = peer_comparison(eligible_profile, [ineligible_profile, borderline_profile])
        assert result["peer_count"] == 2

    def test_strong_cdfi_above_weak(self, eligible_profile, ineligible_profile):
        result = peer_comparison(eligible_profile, [ineligible_profile])
        # Eligible CDFI should rank above ineligible
        assert result["overall_percentile"] >= 50

    def test_standing_is_valid(self, eligible_profile, borderline_profile):
        result = peer_comparison(eligible_profile, [borderline_profile])
        assert result["peer_standing"] in ("top_quartile", "above_median", "below_median")

    def test_metric_ranks_contain_scores(self, eligible_profile, borderline_profile):
        result = peer_comparison(eligible_profile, [borderline_profile])
        for metric in ("net_assets", "lending_capacity_score", "portfolio_quality_score"):
            assert metric in result["metric_ranks"]
