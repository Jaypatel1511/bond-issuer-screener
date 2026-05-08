"""Tests for screening report generation."""

import pytest
from bondscreener.analysis.reports import generate_screening_report, eligibility_summary_table


class TestGenerateScreeningReport:
    def test_returns_string(self, eligible_profile, standard_issuance):
        report = generate_screening_report(eligible_profile, standard_issuance)
        assert isinstance(report, str)

    def test_contains_cdfi_name(self, eligible_profile, standard_issuance):
        report = generate_screening_report(eligible_profile, standard_issuance)
        assert "Opportunity CDFI" in report

    def test_contains_eligible_status(self, eligible_profile, standard_issuance):
        report = generate_screening_report(eligible_profile, standard_issuance)
        assert "ELIGIBLE" in report

    def test_ineligible_report_contains_not_eligible(self, ineligible_profile, standard_issuance):
        report = generate_screening_report(ineligible_profile, standard_issuance)
        assert "NOT ELIGIBLE" in report

    def test_contains_capacity_section(self, eligible_profile, standard_issuance):
        report = generate_screening_report(eligible_profile, standard_issuance)
        assert "Capacity Scores" in report

    def test_contains_bond_capacity(self, eligible_profile, standard_issuance):
        report = generate_screening_report(eligible_profile, standard_issuance)
        assert "Bond Capacity" in report

    def test_ineligible_report_has_recommendations(self, ineligible_profile, standard_issuance):
        report = generate_screening_report(ineligible_profile, standard_issuance)
        assert "Recommendations" in report


class TestEligibilitySummaryTable:
    def test_returns_list(self, eligible_profile, ineligible_profile, standard_issuance):
        rows = eligibility_summary_table(
            [eligible_profile, ineligible_profile],
            [standard_issuance, standard_issuance],
        )
        assert isinstance(rows, list)
        assert len(rows) == 2

    def test_keys_present(self, eligible_profile, standard_issuance):
        rows = eligibility_summary_table([eligible_profile], [standard_issuance])
        row = rows[0]
        for key in ("name", "is_eligible", "capacity_tier", "overall_score", "gap_count"):
            assert key in row

    def test_eligible_is_eligible_true(self, eligible_profile, standard_issuance):
        rows = eligibility_summary_table([eligible_profile], [standard_issuance])
        assert rows[0]["is_eligible"] is True

    def test_ineligible_has_gaps(self, ineligible_profile, standard_issuance):
        rows = eligibility_summary_table([ineligible_profile], [standard_issuance])
        assert rows[0]["gap_count"] > 0

    def test_mismatched_lengths_raises(self, eligible_profile, standard_issuance):
        with pytest.raises(ValueError, match="same length"):
            eligibility_summary_table([eligible_profile], [standard_issuance, standard_issuance])
