from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, EmailStr, Field

from app.db.models import UserType


class CitySummaryResponse(BaseModel):
    id: str
    name: str
    country: str
    currency: str
    timezone: str
    agent_count: int
    total_capital: Decimal
    cash_available: Decimal
    deployed_capital: Decimal
    portfolio_value: Decimal
    market_performance_score: Decimal
    decision_quality_score: Decimal
    open_opportunities: int
    decisions_count: int
    macro_snapshot: dict[str, Any]
    market_snapshot_date: date | None


class CityDetailResponse(BaseModel):
    id: str
    name: str
    country: str
    currency: str
    timezone: str
    macro_profile: dict[str, Any]
    zoning_profile: dict[str, Any]
    transaction_profile: dict[str, Any]
    demand_profile: dict[str, Any]
    risk_profile: dict[str, Any]
    neighborhood_taxonomy: list[str]
    property_types: list[str]
    benchmark_profile: dict[str, Any]
    simulation_profile: dict[str, Any]
    strategic_notes: list[str]


class OpportunityResponse(BaseModel):
    id: str
    title: str
    asset_type: str
    neighborhood: str | None
    currency: str
    asking_price: Decimal
    projected_yield: Decimal | None
    projected_appreciation: Decimal | None
    liquidity_score: Decimal | None
    risk_score: Decimal | None
    opportunity_score: Decimal | None
    zoning_flags: dict[str, Any]


class DecisionResponse(BaseModel):
    id: str
    created_at: datetime
    agent_id: str
    agent_name: str
    strategy_type: str
    action: str
    status: str
    conviction_score: Decimal
    risk_score: Decimal | None
    expected_upside: Decimal | None
    rationale_summary: str
    factor_weights: dict[str, Any]
    guardrail_report: dict[str, Any]
    opportunity_id: str | None
    opportunity_title: str | None
    blocked_reason: str | None


class LeaderboardEntry(BaseModel):
    agent_id: str
    external_id: str
    name: str
    strategy_type: str
    base_currency: str
    starting_capital: Decimal
    current_cash: Decimal | None
    deployed_capital: Decimal | None
    portfolio_value: Decimal | None
    performance_score: Decimal | None
    decision_quality_score: Decimal | None


class SimulationTickRequest(BaseModel):
    city_id: str | None = None
    cycle_date: date | None = None


class SimulationTickResponse(BaseModel):
    simulation_run_id: str
    city_id: str
    cycle_date: date
    status: str
    metrics_snapshot: dict[str, Any]


class WaitlistCreateRequest(BaseModel):
    email: EmailStr
    user_type: UserType
    use_case_interest: str = Field(min_length=10, max_length=2000)
    firm_name: str | None = None
    geography_interest: str | None = None
    ticket_size: str | None = None
    notes: str | None = None


class WaitlistResponse(BaseModel):
    id: str
    email: EmailStr
    user_type: str
    use_case_interest: str
    firm_name: str | None
    geography_interest: str | None
    ticket_size: str | None
    notes: str | None
    created_at: datetime
