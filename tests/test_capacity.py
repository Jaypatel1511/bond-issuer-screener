"""Tests for BGP capacity scoring and bond capacity estimation."""

import pytest
from bondscreener.capacity.analyzer import (
    lending_capacity_score,
    portfolio_quality_score,
    governance_score,
    estimate_bond_capacity,
    compute_capacity_score,
)


class TestLendingCapacityScore:
    def test_eligible_scores_above_50(self, eligible_profile):
        score = lending_capacity_score(eligible_profile)
        assert score > 50

    def test_ineligible_scores_below_eligible(self, eligible_profile, ineligible_profile):
        assert lending_capacity_score(ineligible_profile) < lending_capacity_score(eligible_profile)

    def test_score_in_range(self, eligible_profile):
        score = lending_capacity_score(eligible_profile)
        assert 0 <= score <= 100

    def test_larger_net_assets_improves_score(self):
        import dataclasses
        from bondscreener.data.schema import CDFIProfile
        # Use net_assets below the cap threshold so the increase is measurable
        base = CDFIProfile("X", "2018-01-01", 20_000_000, 2_100_000, 201_000_000, [], [], "state", "clean", "independent_board")
        bigger = dataclasses.replace(base, net_assets=3_000_000)
        assert lending_capacity_score(bigger) > lending_capacity_score(base)


class TestPortfolioQualityScore:
    def test_clean_portfolio_scores_high(self, eligible_profile):
        score = portfolio_quality_score(eligible_profile)
        assert score >= 60

    def test_bad_portfolio_scores_low(self, ineligible_profile):
        score = portfolio_quality_score(ineligible_profile)
        assert score < 40

    def test_score_in_range(self, eligible_profile, ineligible_profile):
        for p in [eligible_profile, ineligible_profile]:
            s = portfolio_quality_score(p)
            assert 0 <= s <= 100

    def test_higher_npl_lowers_score(self, eligible_profile):
        import dataclasses
        bad = dataclasses.replace(eligible_profile, npl_rate=0.20)
        assert portfolio_quality_score(bad) < portfolio_quality_score(eligible_profile)


class TestGovernanceScore:
    def test_clean_independent_scores_high(self, eligible_profile):
        score = governance_score(eligible_profile)
        assert score >= 60

    def test_adverse_controlled_scores_low(self, ineligible_profile):
        score = governance_score(ineligible_profile)
        assert score < 30

    def test_federal_regulator_bonus(self, borderline_profile):
        import dataclasses
        state_profile = dataclasses.replace(borderline_profile, regulator="state")
        federal_score = governance_score(borderline_profile)
        state_score = governance_score(state_profile)
        assert federal_score > state_score


class TestEstimateBondCapacity:
    def test_keys_present(self, eligible_profile):
        result = estimate_bond_capacity(eligible_profile)
        for key in ("leverage_based_max", "deployment_based_max", "recommended_max", "meets_minimum"):
            assert key in result

    def test_eligible_meets_minimum(self, eligible_profile):
        result = estimate_bond_capacity(eligible_profile)
        assert result["meets_minimum"] is True

    def test_ineligible_may_not_meet_minimum(self, ineligible_profile):
        result = estimate_bond_capacity(ineligible_profile)
        # Small CDFI with tiny volume won't reach $100M minimum
        assert result["meets_minimum"] is False

    def test_recommended_max_never_exceeds_bgp_max(self, eligible_profile):
        from bondscreener.data.schema import BGP_THRESHOLDS
        result = estimate_bond_capacity(eligible_profile)
        assert result["recommended_max"] <= BGP_THRESHOLDS["max_bond_size"]

    def test_rationale_present(self, eligible_profile):
        result = estimate_bond_capacity(eligible_profile)
        assert len(result["rationale"]) > 0


class TestComputeCapacityScore:
    def test_returns_capacity_score(self, eligible_profile):
        from bondscreener.data.schema import CapacityScore
        cs = compute_capacity_score(eligible_profile)
        assert isinstance(cs, CapacityScore)

    def test_eligible_is_strong_or_adequate(self, eligible_profile):
        cs = compute_capacity_score(eligible_profile)
        assert cs.tier in ("strong", "adequate")

    def test_ineligible_is_developing(self, ineligible_profile):
        cs = compute_capacity_score(ineligible_profile)
        assert cs.tier == "developing"

    def test_overall_score_in_range(self, eligible_profile):
        cs = compute_capacity_score(eligible_profile)
        assert 0 <= cs.overall_score <= 100

    def test_summary_callable(self, eligible_profile):
        cs = compute_capacity_score(eligible_profile)
        assert "BGP Capacity Score" in cs.summary()
