"""Tests for BGP eligibility checker."""

import pytest
from bondscreener.eligibility.checker import (
    check_basic_eligibility,
    check_portfolio_quality,
    check_governance,
    comprehensive_eligibility_check,
)


class TestCheckBasicEligibility:
    def test_eligible_profile_passes(self, eligible_profile):
        result = check_basic_eligibility(eligible_profile)
        assert result["overall_passed"] is True

    def test_ineligible_profile_fails(self, ineligible_profile):
        result = check_basic_eligibility(ineligible_profile)
        assert result["overall_passed"] is False

    def test_net_assets_check_present(self, eligible_profile):
        result = check_basic_eligibility(eligible_profile)
        assert "net_assets" in result
        assert result["net_assets"]["passed"] is True

    def test_lending_volume_check(self, ineligible_profile):
        result = check_basic_eligibility(ineligible_profile)
        assert result["lending_volume_5yr"]["passed"] is False
        assert result["lending_volume_5yr"]["gap"] > 0

    def test_certification_years_check(self, ineligible_profile):
        result = check_basic_eligibility(ineligible_profile)
        assert result["certification_years"]["passed"] is False

    def test_leverage_ratio_check(self, eligible_profile):
        result = check_basic_eligibility(eligible_profile)
        assert result["leverage_ratio"]["passed"] is True

    def test_gap_is_zero_when_passing(self, eligible_profile):
        result = check_basic_eligibility(eligible_profile)
        assert result["net_assets"]["gap"] == 0.0


class TestCheckPortfolioQuality:
    def test_good_portfolio_passes(self, eligible_profile):
        result = check_portfolio_quality(eligible_profile)
        assert result["overall_passed"] is True

    def test_bad_portfolio_fails(self, ineligible_profile):
        result = check_portfolio_quality(ineligible_profile)
        assert result["overall_passed"] is False

    def test_npl_rate_check(self, ineligible_profile):
        result = check_portfolio_quality(ineligible_profile)
        assert result["npl_rate"]["passed"] is False
        assert result["npl_rate"]["gap"] > 0

    def test_charge_off_check(self, ineligible_profile):
        result = check_portfolio_quality(ineligible_profile)
        assert result["charge_off_rate"]["passed"] is False

    def test_concentration_check(self, ineligible_profile):
        result = check_portfolio_quality(ineligible_profile)
        assert result["single_borrower_concentration"]["passed"] is False

    def test_borderline_may_pass(self, borderline_profile):
        result = check_portfolio_quality(borderline_profile)
        # borderline has npl=6%, co=2.5%, conc=9% — all within thresholds
        assert result["npl_rate"]["passed"] is True
        assert result["charge_off_rate"]["passed"] is True
        assert result["single_borrower_concentration"]["passed"] is True


class TestCheckGovernance:
    def test_clean_independent_board_passes(self, eligible_profile):
        result = check_governance(eligible_profile)
        assert result["overall_passed"] is True
        assert result["audit_status"]["passed"] is True
        assert result["governance_structure"]["passed"] is True

    def test_bad_governance_fails(self, ineligible_profile):
        result = check_governance(ineligible_profile)
        assert result["overall_passed"] is False

    def test_federal_regulator_note(self, borderline_profile):
        result = check_governance(borderline_profile)
        assert result["federal_regulation"]["is_federally_regulated"] is True

    def test_state_regulator_still_passes(self, eligible_profile):
        result = check_governance(eligible_profile)
        # state-regulated but passes because audit and board are OK
        assert result["overall_passed"] is True


class TestComprehensiveEligibilityCheck:
    def test_eligible_profile(self, eligible_profile, standard_issuance):
        result = comprehensive_eligibility_check(eligible_profile, standard_issuance)
        assert result.is_eligible is True

    def test_ineligible_profile(self, ineligible_profile, standard_issuance):
        result = comprehensive_eligibility_check(ineligible_profile, standard_issuance)
        assert result.is_eligible is False

    def test_recommendations_populated_for_ineligible(self, ineligible_profile, standard_issuance):
        result = comprehensive_eligibility_check(ineligible_profile, standard_issuance)
        assert len(result.recommendations) > 0

    def test_gap_analysis_populated_for_ineligible(self, ineligible_profile, standard_issuance):
        result = comprehensive_eligibility_check(ineligible_profile, standard_issuance)
        assert len(result.gap_analysis) > 0

    def test_summary_callable(self, eligible_profile, standard_issuance):
        result = comprehensive_eligibility_check(eligible_profile, standard_issuance)
        summary = result.summary()
        assert "BGP Eligibility" in summary
        assert len(summary) > 50

    def test_bond_size_check_present(self, eligible_profile, standard_issuance):
        result = comprehensive_eligibility_check(eligible_profile, standard_issuance)
        assert "bond_size" in result.threshold_checks_dict
