import enum
import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import Boolean, Date, DateTime, Enum, ForeignKey, Index, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class CityCode(str, enum.Enum):
    NEW_YORK = "new-york"
    LONDON = "london"
    TEL_AVIV = "tel-aviv"


class CurrencyCode(str, enum.Enum):
    USD = "USD"
    GBP = "GBP"
    ILS = "ILS"


class StrategyType(str, enum.Enum):
    VALUE = "value"
    GROWTH = "growth"
    INCOME = "income"
    OPPORTUNISTIC = "opportunistic"
    DISTRESSED = "distressed"
    DEVELOPMENT = "development"
    CORE = "core"
    CORE_PLUS = "core_plus"


class AssetType(str, enum.Enum):
    LAND = "land"
    RESIDENTIAL = "residential"
    COMMERCIAL = "commercial"
    INDUSTRIAL = "industrial"
    MIXED_USE = "mixed_use"
    RENTAL = "rental"


class DecisionAction(str, enum.Enum):
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"
    INVESTIGATE = "investigate"
    LEASE = "lease"
    RENOVATE = "renovate"


class DecisionStatus(str, enum.Enum):
    PROPOSED = "proposed"
    EXECUTED = "executed"
    BLOCKED = "blocked"
    EXPIRED = "expired"


class SimulationStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"


class PositionStatus(str, enum.Enum):
    OPEN = "open"
    CLOSED = "closed"
    PENDING = "pending"


class EventType(str, enum.Enum):
    MARKET_SNAPSHOT = "market_snapshot"
    OPPORTUNITY_PUBLISHED = "opportunity_published"
    DECISION_PROPOSED = "decision_proposed"
    DECISION_EXECUTED = "decision_executed"
    DECISION_BLOCKED = "decision_blocked"
    LEARNING_APPLIED = "learning_applied"


class UserType(str, enum.Enum):
    INVESTOR = "investor"
    FAMILY_OFFICE = "family_office"
    DEVELOPER = "developer"
    PROPTECH = "proptech"
    OTHER = "other"


class MemoryType(str, enum.Enum):
    THESIS = "thesis"
    OUTCOME = "outcome"
    MISTAKE = "mistake"
    COUNTERFACTUAL = "counterfactual"
    MARKET_PATTERN = "market_pattern"


class LearningSignalType(str, enum.Enum):
    CONVICTION_CALIBRATION = "conviction_calibration"
    THESIS_SCORE = "thesis_score"
    RISK_DISCIPLINE = "risk_discipline"
    STRATEGY_SHIFT = "strategy_shift"
    MARKET_PATTERN = "market_pattern"


class MacroScenarioName(str, enum.Enum):
    BASELINE = "baseline"
    UPSIDE = "upside"
    DOWNSIDE = "downside"
    STRESS = "stress"


class CityModel(TimestampMixin, Base):
    __tablename__ = "cities"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[CityCode] = mapped_column(Enum(CityCode, native_enum=False, length=32), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    country: Mapped[str] = mapped_column(String(120), nullable=False)
    currency: Mapped[CurrencyCode] = mapped_column(Enum(CurrencyCode, native_enum=False, length=8), nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False)
    macro_profile: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    zoning_profile: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    transaction_profile: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    demand_profile: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    risk_profile: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    neighborhood_taxonomy: Mapped[list[str]] = mapped_column(ARRAY(String(length=120)), default=list, nullable=False)
    property_types: Mapped[list[str]] = mapped_column(ARRAY(String(length=64)), default=list, nullable=False)
    benchmark_profile: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    simulation_profile: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    strategic_notes: Mapped[list[str]] = mapped_column(ARRAY(String(length=300)), default=list, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    simulation_runs: Mapped[list["SimulationRun"]] = relationship(back_populates="city")
    agents: Mapped[list["AgentProfile"]] = relationship(back_populates="city")
    opportunities: Mapped[list["AssetOpportunity"]] = relationship(back_populates="city")
    market_snapshots: Mapped[list["MarketSnapshot"]] = relationship(back_populates="city")
    events: Mapped[list["SimulationEvent"]] = relationship(back_populates="city")
    neighborhoods: Mapped[list["CityNeighborhood"]] = relationship(back_populates="city")
    asset_rules: Mapped[list["CityAssetRule"]] = relationship(back_populates="city")
    macro_scenarios: Mapped[list["CityMacroScenario"]] = relationship(back_populates="city")


class CityNeighborhood(TimestampMixin, Base):
    __tablename__ = "city_neighborhoods"
    __table_args__ = (
        UniqueConstraint("city_id", "slug", name="uq_city_neighborhoods_city_slug"),
        Index("ix_city_neighborhoods_city_scores", "city_id", "demand_score", "supply_constraint_score"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    city_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cities.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    slug: Mapped[str] = mapped_column(String(140), nullable=False)
    district: Mapped[str | None] = mapped_column(String(120), nullable=True)
    demand_score: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    supply_constraint_score: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    liquidity_score: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    regulatory_friction_score: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    price_index: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)
    rent_growth_bias: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)
    development_intensity: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    primary_asset_types: Mapped[list[str]] = mapped_column(ARRAY(String(length=32)), default=list, nullable=False)
    demand_drivers: Mapped[list[str]] = mapped_column(ARRAY(String(length=120)), default=list, nullable=False)
    risk_notes: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    city: Mapped["CityModel"] = relationship(back_populates="neighborhoods")
    opportunities: Mapped[list["AssetOpportunity"]] = relationship(back_populates="neighborhood_ref")


class CityAssetRule(TimestampMixin, Base):
    __tablename__ = "city_asset_rules"
    __table_args__ = (
        UniqueConstraint("city_id", "asset_type", name="uq_city_asset_rules_city_asset_type"),
        Index("ix_city_asset_rules_city_asset_type", "city_id", "asset_type"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    city_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cities.id", ondelete="CASCADE"), nullable=False)
    asset_type: Mapped[AssetType] = mapped_column(Enum(AssetType, native_enum=False, length=32), nullable=False)
    acquisition_friction_score: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    zoning_friction_score: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    transaction_tax_rate: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)
    closing_days_min: Mapped[int] = mapped_column(nullable=False)
    closing_days_max: Mapped[int] = mapped_column(nullable=False)
    base_yield_min: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)
    base_yield_max: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)
    appreciation_min: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)
    appreciation_max: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)
    liquidity_baseline: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    risk_baseline: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    leverage_max: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    renovation_uplift: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)
    regulatory_notes: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    city: Mapped["CityModel"] = relationship(back_populates="asset_rules")


class CityMacroScenario(TimestampMixin, Base):
    __tablename__ = "city_macro_scenarios"
    __table_args__ = (
        UniqueConstraint("city_id", "name", name="uq_city_macro_scenarios_city_name"),
        Index("ix_city_macro_scenarios_city_probability", "city_id", "probability_weight"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    city_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cities.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[MacroScenarioName] = mapped_column(
        Enum(MacroScenarioName, native_enum=False, length=32),
        nullable=False,
    )
    interest_rate_pressure: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    capital_availability: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    construction_cost_pressure: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    employment_momentum: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    political_risk: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    currency_volatility: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    demand_multiplier: Mapped[Decimal] = mapped_column(Numeric(6, 4), nullable=False)
    supply_pressure: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    probability_weight: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    scenario_notes: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    city: Mapped["CityModel"] = relationship(back_populates="macro_scenarios")


class SimulationRun(TimestampMixin, Base):
    __tablename__ = "simulation_runs"
    __table_args__ = (
        Index("ix_simulation_runs_city_cycle_date", "city_id", "cycle_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    city_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cities.id", ondelete="CASCADE"), nullable=False)
    cycle_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[SimulationStatus] = mapped_column(
        Enum(SimulationStatus, native_enum=False, length=32),
        default=SimulationStatus.PENDING,
        nullable=False,
    )
    random_seed: Mapped[int | None] = mapped_column(nullable=True)
    config_snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    metrics_snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    city: Mapped["CityModel"] = relationship(back_populates="simulation_runs")
    market_snapshots: Mapped[list["MarketSnapshot"]] = relationship(back_populates="simulation_run")
    opportunities: Mapped[list["AssetOpportunity"]] = relationship(back_populates="simulation_run")
    decisions: Mapped[list["DecisionResult"]] = relationship(back_populates="simulation_run")
    events: Mapped[list["SimulationEvent"]] = relationship(back_populates="simulation_run")


class MarketSnapshot(TimestampMixin, Base):
    __tablename__ = "market_snapshots"
    __table_args__ = (
        Index("ix_market_snapshots_city_snapshot_date", "city_id", "snapshot_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    city_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cities.id", ondelete="CASCADE"), nullable=False)
    simulation_run_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("simulation_runs.id", ondelete="SET NULL"),
        nullable=True,
    )
    snapshot_date: Mapped[date] = mapped_column(Date, nullable=False)
    macro_indicators: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    supply_signals: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    demand_signals: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    benchmark_return: Mapped[Decimal | None] = mapped_column(Numeric(12, 4), nullable=True)
    volatility_index: Mapped[Decimal | None] = mapped_column(Numeric(12, 4), nullable=True)
    data_freshness_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    city: Mapped["CityModel"] = relationship(back_populates="market_snapshots")
    simulation_run: Mapped["SimulationRun | None"] = relationship(back_populates="market_snapshots")


class AgentProfile(TimestampMixin, Base):
    __tablename__ = "agents"
    __table_args__ = (
        UniqueConstraint("city_id", "external_id", name="uq_agents_city_external_id"),
        Index("ix_agents_city_strategy", "city_id", "strategy_type"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    city_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cities.id", ondelete="CASCADE"), nullable=False)
    external_id: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    strategy_type: Mapped[StrategyType] = mapped_column(
        Enum(StrategyType, native_enum=False, length=32),
        nullable=False,
    )
    base_currency: Mapped[CurrencyCode] = mapped_column(Enum(CurrencyCode, native_enum=False, length=8), nullable=False)
    starting_capital: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    current_capital: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    risk_tolerance: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    leverage_limit: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False, default=Decimal("1.00"))
    hold_period_days: Mapped[int] = mapped_column(nullable=False)
    profile: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    target_asset_types: Mapped[list[str]] = mapped_column(ARRAY(String(length=32)), default=list, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    city: Mapped["CityModel"] = relationship(back_populates="agents")
    portfolio: Mapped["PortfolioState | None"] = relationship(back_populates="agent", uselist=False)
    decisions: Mapped[list["DecisionResult"]] = relationship(back_populates="agent")
    memories: Mapped[list["AgentMemory"]] = relationship(back_populates="agent")
    learning_signals: Mapped[list["AgentLearningSignal"]] = relationship(back_populates="agent")
    events: Mapped[list["SimulationEvent"]] = relationship(back_populates="agent")


class AssetOpportunity(TimestampMixin, Base):
    __tablename__ = "asset_opportunities"
    __table_args__ = (
        UniqueConstraint("city_id", "external_ref", name="uq_asset_opportunities_city_external_ref"),
        Index("ix_asset_opportunities_city_asset_type", "city_id", "asset_type"),
        Index("ix_asset_opportunities_city_opportunity_score", "city_id", "opportunity_score"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    city_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cities.id", ondelete="CASCADE"), nullable=False)
    neighborhood_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("city_neighborhoods.id", ondelete="SET NULL"),
        nullable=True,
    )
    simulation_run_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("simulation_runs.id", ondelete="SET NULL"),
        nullable=True,
    )
    external_ref: Mapped[str] = mapped_column(String(128), nullable=False)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    asset_type: Mapped[AssetType] = mapped_column(Enum(AssetType, native_enum=False, length=32), nullable=False)
    neighborhood: Mapped[str | None] = mapped_column(String(120), nullable=True)
    currency: Mapped[CurrencyCode] = mapped_column(Enum(CurrencyCode, native_enum=False, length=8), nullable=False)
    asking_price: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    projected_yield: Mapped[Decimal | None] = mapped_column(Numeric(8, 4), nullable=True)
    projected_appreciation: Mapped[Decimal | None] = mapped_column(Numeric(8, 4), nullable=True)
    liquidity_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 4), nullable=True)
    risk_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 4), nullable=True)
    opportunity_score: Mapped[Decimal | None] = mapped_column(Numeric(6, 4), nullable=True)
    zoning_flags: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    opportunity_factors: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    availability_window: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    city: Mapped["CityModel"] = relationship(back_populates="opportunities")
    neighborhood_ref: Mapped["CityNeighborhood | None"] = relationship(back_populates="opportunities")
    simulation_run: Mapped["SimulationRun | None"] = relationship(back_populates="opportunities")
    decisions: Mapped[list["DecisionResult"]] = relationship(back_populates="opportunity")
    positions: Mapped[list["PortfolioPosition"]] = relationship(back_populates="opportunity")


class PortfolioState(TimestampMixin, Base):
    __tablename__ = "portfolios"
    __table_args__ = (
        UniqueConstraint("agent_id", name="uq_portfolios_agent_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("agents.id", ondelete="CASCADE"), nullable=False)
    cash_balance: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    deployed_capital: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False, default=Decimal("0.00"))
    current_value: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False, default=Decimal("0.00"))
    realized_pnl: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False, default=Decimal("0.00"))
    unrealized_pnl: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False, default=Decimal("0.00"))
    performance_score: Mapped[Decimal | None] = mapped_column(Numeric(6, 4), nullable=True)
    decision_quality_score: Mapped[Decimal | None] = mapped_column(Numeric(6, 4), nullable=True)
    as_of: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    agent: Mapped["AgentProfile"] = relationship(back_populates="portfolio")
    positions: Mapped[list["PortfolioPosition"]] = relationship(back_populates="portfolio")


class PortfolioPosition(TimestampMixin, Base):
    __tablename__ = "portfolio_positions"
    __table_args__ = (
        Index("ix_portfolio_positions_portfolio_status", "portfolio_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    portfolio_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("portfolios.id", ondelete="CASCADE"), nullable=False)
    opportunity_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("asset_opportunities.id", ondelete="SET NULL"),
        nullable=True,
    )
    asset_type: Mapped[AssetType] = mapped_column(Enum(AssetType, native_enum=False, length=32), nullable=False)
    asset_name: Mapped[str] = mapped_column(String(240), nullable=False)
    acquisition_price: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    current_value: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    units: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False, default=Decimal("1.0000"))
    status: Mapped[PositionStatus] = mapped_column(
        Enum(PositionStatus, native_enum=False, length=32),
        default=PositionStatus.OPEN,
        nullable=False,
    )
    position_details: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    acquired_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    disposed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    portfolio: Mapped["PortfolioState"] = relationship(back_populates="positions")
    opportunity: Mapped["AssetOpportunity | None"] = relationship(back_populates="positions")


class DecisionResult(TimestampMixin, Base):
    __tablename__ = "decisions"
    __table_args__ = (
        Index("ix_decisions_agent_created_at", "agent_id", "created_at"),
        Index("ix_decisions_city_action_status", "city_id", "action", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    simulation_run_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("simulation_runs.id", ondelete="SET NULL"),
        nullable=True,
    )
    city_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cities.id", ondelete="CASCADE"), nullable=False)
    agent_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("agents.id", ondelete="CASCADE"), nullable=False)
    opportunity_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("asset_opportunities.id", ondelete="SET NULL"),
        nullable=True,
    )
    action: Mapped[DecisionAction] = mapped_column(
        Enum(DecisionAction, native_enum=False, length=32),
        nullable=False,
    )
    status: Mapped[DecisionStatus] = mapped_column(
        Enum(DecisionStatus, native_enum=False, length=32),
        default=DecisionStatus.PROPOSED,
        nullable=False,
    )
    conviction_score: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    risk_score: Mapped[Decimal | None] = mapped_column(Numeric(5, 4), nullable=True)
    expected_upside: Mapped[Decimal | None] = mapped_column(Numeric(8, 4), nullable=True)
    expected_holding_days: Mapped[int | None] = mapped_column(nullable=True)
    rationale_summary: Mapped[str] = mapped_column(Text, nullable=False)
    factor_weights: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    guardrail_report: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    blocked_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    executed_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    simulation_run: Mapped["SimulationRun | None"] = relationship(back_populates="decisions")
    agent: Mapped["AgentProfile"] = relationship(back_populates="decisions")
    opportunity: Mapped["AssetOpportunity | None"] = relationship(back_populates="decisions")
    memories: Mapped[list["AgentMemory"]] = relationship(back_populates="decision")
    events: Mapped[list["SimulationEvent"]] = relationship(back_populates="decision")


class AgentMemory(TimestampMixin, Base):
    __tablename__ = "agent_memories"
    __table_args__ = (
        Index("ix_agent_memories_agent_memory_type", "agent_id", "memory_type"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("agents.id", ondelete="CASCADE"), nullable=False)
    decision_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("decisions.id", ondelete="SET NULL"), nullable=True)
    memory_type: Mapped[MemoryType] = mapped_column(
        Enum(MemoryType, native_enum=False, length=32),
        nullable=False,
    )
    thesis: Mapped[str] = mapped_column(Text, nullable=False)
    outcome_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence_at_decision: Mapped[Decimal | None] = mapped_column(Numeric(5, 4), nullable=True)
    expected_return: Mapped[Decimal | None] = mapped_column(Numeric(8, 4), nullable=True)
    realized_return: Mapped[Decimal | None] = mapped_column(Numeric(8, 4), nullable=True)
    tags: Mapped[list[str]] = mapped_column(ARRAY(String(length=64)), default=list, nullable=False)
    memory_payload: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)

    agent: Mapped["AgentProfile"] = relationship(back_populates="memories")
    decision: Mapped["DecisionResult | None"] = relationship(back_populates="memories")
    learning_signals: Mapped[list["AgentLearningSignal"]] = relationship(back_populates="memory")


class AgentLearningSignal(TimestampMixin, Base):
    __tablename__ = "agent_learning_signals"
    __table_args__ = (
        Index("ix_agent_learning_signals_agent_signal_type", "agent_id", "signal_type"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("agents.id", ondelete="CASCADE"), nullable=False)
    memory_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("agent_memories.id", ondelete="SET NULL"),
        nullable=True,
    )
    signal_type: Mapped[LearningSignalType] = mapped_column(
        Enum(LearningSignalType, native_enum=False, length=32),
        nullable=False,
    )
    score: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)
    source: Mapped[str] = mapped_column(String(120), nullable=False)
    feature_vector: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    applied_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    agent: Mapped["AgentProfile"] = relationship(back_populates="learning_signals")
    memory: Mapped["AgentMemory | None"] = relationship(back_populates="learning_signals")


class SimulationEvent(TimestampMixin, Base):
    __tablename__ = "simulation_events"
    __table_args__ = (
        Index("ix_simulation_events_city_occurred_at", "city_id", "occurred_at"),
        Index("ix_simulation_events_run_event_type", "simulation_run_id", "event_type"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    simulation_run_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("simulation_runs.id", ondelete="SET NULL"),
        nullable=True,
    )
    city_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cities.id", ondelete="CASCADE"), nullable=False)
    agent_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("agents.id", ondelete="SET NULL"), nullable=True)
    decision_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("decisions.id", ondelete="SET NULL"),
        nullable=True,
    )
    event_type: Mapped[EventType] = mapped_column(Enum(EventType, native_enum=False, length=48), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)

    simulation_run: Mapped["SimulationRun | None"] = relationship(back_populates="events")
    city: Mapped["CityModel"] = relationship(back_populates="events")
    agent: Mapped["AgentProfile | None"] = relationship(back_populates="events")
    decision: Mapped["DecisionResult | None"] = relationship(back_populates="events")


class WaitlistUser(TimestampMixin, Base):
    __tablename__ = "waitlist_users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(320), unique=True, nullable=False)
    user_type: Mapped[UserType] = mapped_column(Enum(UserType, native_enum=False, length=32), nullable=False)
    use_case_interest: Mapped[str] = mapped_column(Text, nullable=False)
    firm_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    geography_interest: Mapped[str | None] = mapped_column(String(160), nullable=True)
    ticket_size: Mapped[str | None] = mapped_column(String(64), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
