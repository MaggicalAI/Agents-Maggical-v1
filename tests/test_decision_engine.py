from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import uuid4

from app.db.models import (
    AgentProfile,
    AssetOpportunity,
    AssetType,
    CityCode,
    CityModel,
    CurrencyCode,
    DecisionAction,
    MarketSnapshot,
    PortfolioState,
    StrategyType,
)
from app.services.decision_engine import ConflictResolutionService, DecisionCandidate, GuardrailService, OpportunityScoringService


def test_income_agent_prefers_rental_lease_when_guardrails_pass() -> None:
    city = _city()
    agent = _agent(strategy_type=StrategyType.INCOME, target_asset_types=["rental", "residential"])
    opportunity = _opportunity(asset_type=AssetType.RENTAL, risk_score=Decimal("0.3500"))
    snapshot = _snapshot(city)

    evaluation = OpportunityScoringService().evaluate(agent, opportunity, snapshot)
    guardrails = GuardrailService().evaluate(city, agent, evaluation, snapshot)

    assert evaluation.action == DecisionAction.LEASE
    assert evaluation.conviction_score > Decimal("0.6000")
    assert guardrails.allowed is True


def test_guardrails_block_when_risk_exceeds_persona_threshold() -> None:
    city = _city()
    agent = _agent(risk_tolerance=Decimal("0.3000"))
    opportunity = _opportunity(asset_type=AssetType.COMMERCIAL, risk_score=Decimal("0.8500"))
    snapshot = _snapshot(city)

    evaluation = OpportunityScoringService().evaluate(agent, opportunity, snapshot)
    guardrails = GuardrailService().evaluate(city, agent, evaluation, snapshot)

    assert guardrails.allowed is False
    assert "Risk exceeds persona threshold" in (guardrails.blocked_reason or "")


def test_conflict_resolution_keeps_highest_conviction_candidate() -> None:
    city = _city()
    snapshot = _snapshot(city)
    opportunity = _opportunity(asset_type=AssetType.RESIDENTIAL, risk_score=Decimal("0.2800"))
    scoring = OpportunityScoringService()

    first_agent = _agent(name="First", current_capital=Decimal("7000000"))
    second_agent = _agent(name="Second", current_capital=Decimal("12000000"))
    first_eval = scoring.evaluate(first_agent, opportunity, snapshot)
    second_eval = scoring.evaluate(second_agent, opportunity, snapshot)

    first_candidate = DecisionCandidate(first_agent, first_eval, GuardrailService().evaluate(city, first_agent, first_eval, snapshot))
    second_candidate = DecisionCandidate(
        second_agent,
        second_eval,
        GuardrailService().evaluate(city, second_agent, second_eval, snapshot),
    )

    resolution = ConflictResolutionService().resolve([first_candidate, second_candidate])

    assert second_agent.id.hex in resolution.winners
    assert first_agent.id.hex in resolution.losers


def _city() -> CityModel:
    return CityModel(
        id=uuid4(),
        code=CityCode.NEW_YORK,
        name="New York",
        country="United States",
        currency=CurrencyCode.USD,
        timezone="America/New_York",
        macro_profile={},
        zoning_profile={},
        transaction_profile={},
        demand_profile={},
        risk_profile={},
        neighborhood_taxonomy=["Manhattan"],
        property_types=["land", "residential", "commercial", "industrial", "mixed_use", "rental"],
        benchmark_profile={},
        simulation_profile={},
        strategic_notes=[],
        is_active=True,
    )


def _agent(
    name: str = "Test Agent",
    strategy_type: StrategyType = StrategyType.VALUE,
    target_asset_types: list[str] | None = None,
    risk_tolerance: Decimal = Decimal("0.6500"),
    current_capital: Decimal = Decimal("10000000"),
) -> AgentProfile:
    agent = AgentProfile(
        id=uuid4(),
        city_id=uuid4(),
        external_id=f"{name.lower().replace(' ', '-')}-001",
        name=name,
        strategy_type=strategy_type,
        base_currency=CurrencyCode.USD,
        starting_capital=current_capital,
        current_capital=current_capital,
        risk_tolerance=risk_tolerance,
        leverage_limit=Decimal("1.4000"),
        hold_period_days=720,
        profile={},
        target_asset_types=target_asset_types or ["residential", "commercial"],
        is_active=True,
    )
    agent.portfolio = PortfolioState(
        id=uuid4(),
        agent_id=agent.id,
        cash_balance=current_capital,
        deployed_capital=Decimal("0.00"),
        current_value=current_capital,
        realized_pnl=Decimal("0.00"),
        unrealized_pnl=Decimal("0.00"),
        performance_score=Decimal("50.0000"),
        decision_quality_score=Decimal("50.0000"),
        as_of=datetime.now(timezone.utc),
    )
    return agent


def _opportunity(asset_type: AssetType, risk_score: Decimal) -> AssetOpportunity:
    return AssetOpportunity(
        id=uuid4(),
        city_id=uuid4(),
        external_ref="opp-001",
        title="Test Opportunity",
        asset_type=asset_type,
        neighborhood="Manhattan",
        currency=CurrencyCode.USD,
        asking_price=Decimal("2500000"),
        projected_yield=Decimal("0.0700"),
        projected_appreciation=Decimal("0.0500"),
        liquidity_score=Decimal("0.7000"),
        risk_score=risk_score,
        opportunity_score=Decimal("30.0000"),
        zoning_flags={},
        opportunity_factors={},
        availability_window={},
        is_active=True,
    )


def _snapshot(city: CityModel) -> MarketSnapshot:
    return MarketSnapshot(
        id=uuid4(),
        city_id=city.id,
        snapshot_date=date.today(),
        macro_indicators={"capital_availability": 0.8, "interest_rate_pressure": 0.4},
        supply_signals={"rental_supply": 0.35, "residential_supply": 0.4, "commercial_supply": 0.42},
        demand_signals={"rental_demand": 0.82, "residential_demand": 0.78, "commercial_demand": 0.66},
        benchmark_return=Decimal("0.0300"),
        volatility_index=Decimal("0.2000"),
        data_freshness_at=datetime.now(timezone.utc),
    )
