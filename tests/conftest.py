"""Shared fixtures for bond-issuer-screener tests."""

import pytest
from bondscreener.data.schema import CDFIProfile, BondIssuance


@pytest.fixture
def eligible_profile():
    return CDFIProfile(
        name="Opportunity CDFI",
        certification_date="2018-06-01",
        total_assets=120_000_000,
        net_assets=15_000_000,
        total_lending_volume_5yr=350_000_000,
        sectors_served=["small_business", "affordable_housing"],
        geographic_areas=["IL", "IN", "WI"],
        regulator="state",
        audit_status="clean",
        governance_structure="independent_board",
        npl_rate=0.04,
        charge_off_rate=0.015,
        single_borrower_concentration=0.07,
    )


@pytest.fixture
def ineligible_profile():
    return CDFIProfile(
        name="Small Community Fund",
        certification_date="2025-01-01",
        total_assets=8_000_000,
        net_assets=1_000_000,
        total_lending_volume_5yr=20_000_000,
        sectors_served=["small_business"],
        geographic_areas=["KY"],
        regulator="state",
        audit_status="qualified",
        governance_structure="controlled_entity",
        npl_rate=0.18,
        charge_off_rate=0.07,
        single_borrower_concentration=0.15,
    )


@pytest.fixture
def borderline_profile():
    return CDFIProfile(
        name="Borderline CDFI",
        certification_date="2021-01-01",
        total_assets=30_000_000,
        net_assets=2_500_000,
        total_lending_volume_5yr=210_000_000,
        sectors_served=["community_facility"],
        geographic_areas=["OH"],
        regulator="OCC",
        audit_status="clean",
        governance_structure="independent_board",
        npl_rate=0.06,
        charge_off_rate=0.025,
        single_borrower_concentration=0.09,
    )


@pytest.fixture
def standard_issuance():
    return BondIssuance(
        proposed_amount=150_000_000,
        term_years=15,
        intended_use="Community facility and small business lending in underserved markets",
        expected_lending_pace=40_000_000,
        projected_portfolio_composition={"small_business": 0.60, "community_facility": 0.40},
    )


@pytest.fixture
def large_issuance():
    return BondIssuance(
        proposed_amount=500_000_000,
        term_years=30,
        intended_use="Affordable housing and economic development",
        expected_lending_pace=100_000_000,
        projected_portfolio_composition={"affordable_housing": 0.70, "small_business": 0.30},
    )
