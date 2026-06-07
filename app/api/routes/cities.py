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
from app.schemas.simulation import CityDetailResponse, CitySummaryResponse, DecisionResponse, LeaderboardEntry, OpportunityResponse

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
