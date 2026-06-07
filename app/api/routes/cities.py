from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import get_city_by_id
from app.db.models import CityModel
from app.db.session import get_db
from app.repositories.agents import AgentRepository
from app.repositories.cities import CityRepository
from app.repositories.decisions import DecisionRepository
from app.repositories.opportunities import OpportunityRepository
from app.schemas.api import CityCatalogEntry
from app.schemas.simulation import (
    CityAssetRuleResponse,
    CityDetailResponse,
    CityMacroScenarioResponse,
    CityNeighborhoodResponse,
    CitySummaryResponse,
    DecisionResponse,
    LeaderboardEntry,
    OpportunityResponse,
)

router = APIRouter()


@router.get("", response_model=list[CityCatalogEntry])
def list_cities(session: Session = Depends(get_db)) -> list[CityCatalogEntry]:
    cities = CityRepository(session).list_cities()
    return [
        CityCatalogEntry(
            id=city.code.value,
            name=city.name,
            currency=city.currency.value,
            country=city.country,
            timezone=city.timezone,
        )
        for city in cities
    ]


@router.get("/{city_id}", response_model=CityDetailResponse)
def city_detail(city: CityModel = Depends(get_city_by_id)) -> CityDetailResponse:
    return CityDetailResponse(
        id=city.code.value,
        name=city.name,
        country=city.country,
        currency=city.currency.value,
        timezone=city.timezone,
        macro_profile=city.macro_profile,
        zoning_profile=city.zoning_profile,
        transaction_profile=city.transaction_profile,
        demand_profile=city.demand_profile,
        risk_profile=city.risk_profile,
        neighborhood_taxonomy=city.neighborhood_taxonomy,
        property_types=city.property_types,
        benchmark_profile=city.benchmark_profile,
        simulation_profile=city.simulation_profile,
        strategic_notes=city.strategic_notes,
        neighborhoods=[
            CityNeighborhoodResponse(
                name=neighborhood.name,
                slug=neighborhood.slug,
                district=neighborhood.district,
                demand_score=neighborhood.demand_score,
                supply_constraint_score=neighborhood.supply_constraint_score,
                liquidity_score=neighborhood.liquidity_score,
                regulatory_friction_score=neighborhood.regulatory_friction_score,
                price_index=neighborhood.price_index,
                rent_growth_bias=neighborhood.rent_growth_bias,
                development_intensity=neighborhood.development_intensity,
                primary_asset_types=neighborhood.primary_asset_types,
                demand_drivers=neighborhood.demand_drivers,
                risk_notes=neighborhood.risk_notes,
            )
            for neighborhood in sorted(city.neighborhoods, key=lambda item: item.name)
            if neighborhood.is_active
        ],
        asset_rules=[
            CityAssetRuleResponse(
                asset_type=rule.asset_type.value,
                acquisition_friction_score=rule.acquisition_friction_score,
                zoning_friction_score=rule.zoning_friction_score,
                transaction_tax_rate=rule.transaction_tax_rate,
                closing_days_min=rule.closing_days_min,
                closing_days_max=rule.closing_days_max,
                base_yield_min=rule.base_yield_min,
                base_yield_max=rule.base_yield_max,
                appreciation_min=rule.appreciation_min,
                appreciation_max=rule.appreciation_max,
                liquidity_baseline=rule.liquidity_baseline,
                risk_baseline=rule.risk_baseline,
                leverage_max=rule.leverage_max,
                renovation_uplift=rule.renovation_uplift,
                regulatory_notes=rule.regulatory_notes,
            )
            for rule in sorted(city.asset_rules, key=lambda item: item.asset_type.value)
            if rule.is_active
        ],
        macro_scenarios=[
            CityMacroScenarioResponse(
                name=scenario.name.value,
                interest_rate_pressure=scenario.interest_rate_pressure,
                capital_availability=scenario.capital_availability,
                construction_cost_pressure=scenario.construction_cost_pressure,
                employment_momentum=scenario.employment_momentum,
                political_risk=scenario.political_risk,
                currency_volatility=scenario.currency_volatility,
                demand_multiplier=scenario.demand_multiplier,
                supply_pressure=scenario.supply_pressure,
                probability_weight=scenario.probability_weight,
                scenario_notes=scenario.scenario_notes,
            )
            for scenario in sorted(city.macro_scenarios, key=lambda item: item.name.value)
            if scenario.is_active
        ],
    )


@router.get("/{city_id}/summary", response_model=CitySummaryResponse)
def city_summary(city: CityModel = Depends(get_city_by_id), session: Session = Depends(get_db)) -> CitySummaryResponse:
    summary = CityRepository(session).get_summary(city.id)
    return CitySummaryResponse.model_validate(summary)


@router.get("/{city_id}/opportunities", response_model=list[OpportunityResponse])
def city_opportunities(
    city: CityModel = Depends(get_city_by_id),
    session: Session = Depends(get_db),
) -> list[OpportunityResponse]:
    opportunities = OpportunityRepository(session).top_for_city(city)
    return [
        OpportunityResponse(
            id=str(opportunity.id),
            title=opportunity.title,
            asset_type=opportunity.asset_type.value,
            neighborhood=opportunity.neighborhood,
            currency=opportunity.currency.value,
            asking_price=opportunity.asking_price,
            projected_yield=opportunity.projected_yield,
            projected_appreciation=opportunity.projected_appreciation,
            liquidity_score=opportunity.liquidity_score,
            risk_score=opportunity.risk_score,
            opportunity_score=opportunity.opportunity_score,
            zoning_flags=opportunity.zoning_flags,
        )
        for opportunity in opportunities
    ]


@router.get("/{city_id}/decisions", response_model=list[DecisionResponse])
def city_decisions(
    city: CityModel = Depends(get_city_by_id),
    session: Session = Depends(get_db),
) -> list[DecisionResponse]:
    decisions = DecisionRepository(session).recent_for_city(city)
    return [
        DecisionResponse(
            id=str(decision.id),
            created_at=decision.created_at,
            agent_id=str(decision.agent.id),
            agent_name=decision.agent.name,
            strategy_type=decision.agent.strategy_type.value,
            action=decision.action.value,
            status=decision.status.value,
            conviction_score=decision.conviction_score,
            risk_score=decision.risk_score,
            expected_upside=decision.expected_upside,
            rationale_summary=decision.rationale_summary,
            factor_weights=decision.factor_weights,
            guardrail_report=decision.guardrail_report,
            opportunity_id=str(decision.opportunity.id) if decision.opportunity else None,
            opportunity_title=decision.opportunity.title if decision.opportunity else None,
            blocked_reason=decision.blocked_reason,
        )
        for decision in decisions
    ]


@router.get("/{city_id}/leaderboard", response_model=list[LeaderboardEntry])
def city_leaderboard(
    city: CityModel = Depends(get_city_by_id),
    session: Session = Depends(get_db),
) -> list[LeaderboardEntry]:
    rows = AgentRepository(session).list_leaderboard(city)
    return [
        LeaderboardEntry(
            agent_id=str(agent.id),
            external_id=agent.external_id,
            name=agent.name,
            strategy_type=agent.strategy_type.value,
            base_currency=agent.base_currency.value,
            starting_capital=agent.starting_capital,
            current_cash=portfolio.cash_balance if portfolio else None,
            deployed_capital=portfolio.deployed_capital if portfolio else None,
            portfolio_value=portfolio.current_value if portfolio else None,
            performance_score=portfolio.performance_score if portfolio else None,
            decision_quality_score=portfolio.decision_quality_score if portfolio else None,
        )
        for agent, portfolio in rows
    ]
