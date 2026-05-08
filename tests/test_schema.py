"""Tests for BGP screener data schema."""

import pytest
from bondscreener.data.schema import (
    CDFIProfile,
    BondIssuance,
    EligibilityResult,
    CapacityScore,
    BGP_THRESHOLDS,
    TIER_DEFINITIONS,
)


class TestCDFIProfile:
    def test_basic_creation(self, eligible_profile):
        assert eligible_profile.name == "Opportunity CDFI"
        assert eligible_profile.total_assets == 120_000_000

    def test_invalid_total_assets(self):
        with pytest.raises(ValueError, match="total_assets"):
            CDFIProfile("X", "2020-01-01", -1, 1_000_000, 50_000_000, [], [], "state", "clean", "independent_board")

    def test_net_assets_exceeds_total(self):
        with pytest.raises(ValueError, match="net_assets cannot exceed"):
            CDFIProfile("X", "2020-01-01", 5_000_000, 6_000_000, 50_000_000, [], [], "state", "clean", "independent_board")

    def test_invalid_audit_status(self):
        with pytest.raises(ValueError, match="audit_status"):
            CDFIProfile("X", "2020-01-01", 10_000_000, 2_000_000, 50_000_000, [], [], "state", "unaudited", "independent_board")

    def test_invalid_governance(self):
        with pytest.raises(ValueError, match="governance_structure"):
            CDFIProfile("X", "2020-01-01", 10_000_000, 2_000_000, 50_000_000, [], [], "state", "clean", "partnership")

    def test_leverage_ratio(self, eligible_profile):
        expected = 15_000_000 / 120_000_000
        assert eligible_profile.leverage_ratio == pytest.approx(expected)

    def test_years_certified_positive(self, eligible_profile):
        assert eligible_profile.years_certified > 0

    def test_default_npl_rate(self):
        p = CDFIProfile("X", "2020-01-01", 10_000_000, 2_000_000, 50_000_000, [], [], "state", "clean", "independent_board")
        assert p.npl_rate == 0.05


class TestBondIssuance:
    def test_basic_creation(self, standard_issuance):
        assert standard_issuance.proposed_amount == 150_000_000

    def test_composition_must_sum_to_one(self):
        with pytest.raises(ValueError, match="sum to 1.0"):
            BondIssuance(150_000_000, 15, "test", 30_000_000, {"a": 0.50, "b": 0.30})

    def test_below_min_bond_size(self):
        with pytest.raises(ValueError, match="proposed_amount must be"):
            BondIssuance(50_000_000, 10, "test", 10_000_000, {"a": 1.0})

    def test_term_too_long(self):
        with pytest.raises(ValueError, match="term_years"):
            BondIssuance(150_000_000, 35, "test", 30_000_000, {"a": 1.0})


class TestCapacityScoreSummary:
    def test_summary_contains_tier(self):
        cs = CapacityScore(70.0, 65.0, 80.0, 71.0, "strong")
        assert "STRONG" in cs.summary()
        assert "71.0" in cs.summary()


class TestBGPConstants:
    def test_min_net_assets(self):
        assert BGP_THRESHOLDS["min_net_assets"] == 2_000_000

    def test_min_lending_volume(self):
        assert BGP_THRESHOLDS["min_lending_volume_5yr"] == 200_000_000

    def test_min_bond_size(self):
        assert BGP_THRESHOLDS["min_bond_size"] == 100_000_000

    def test_tier_definitions_complete(self):
        for tier in ("strong", "adequate", "developing"):
            assert tier in TIER_DEFINITIONS

    def test_tier_thresholds_descending(self):
        strong = TIER_DEFINITIONS["strong"]["min_overall_score"]
        adequate = TIER_DEFINITIONS["adequate"]["min_overall_score"]
        developing = TIER_DEFINITIONS["developing"]["min_overall_score"]
        assert strong > adequate >= developing
