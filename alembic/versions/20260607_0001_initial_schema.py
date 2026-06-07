"""Initial PostgreSQL schema for city simulations."""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "20260607_0001"
down_revision: str | None = None
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


city_code_enum = sa.Enum("new-york", "london", "tel-aviv", name="citycode", native_enum=False, length=32)
currency_code_enum = sa.Enum("USD", "GBP", "ILS", name="currencycode", native_enum=False, length=8)
strategy_type_enum = sa.Enum(
    "value",
    "growth",
    "income",
    "opportunistic",
    "distressed",
    "development",
    "core",
    "core_plus",
    name="strategytype",
    native_enum=False,
    length=32,
)
asset_type_enum = sa.Enum(
    "land",
    "residential",
    "commercial",
    "industrial",
    "mixed_use",
    "rental",
    name="assettype",
    native_enum=False,
    length=32,
)
decision_action_enum = sa.Enum(
    "buy",
    "sell",
    "hold",
    "investigate",
    "lease",
    "renovate",
    name="decisionaction",
    native_enum=False,
    length=32,
)
decision_status_enum = sa.Enum(
    "proposed",
    "executed",
    "blocked",
    "expired",
    name="decisionstatus",
    native_enum=False,
    length=32,
)
simulation_status_enum = sa.Enum(
    "pending",
    "running",
    "paused",
    "completed",
    "failed",
    name="simulationstatus",
    native_enum=False,
    length=32,
)
position_status_enum = sa.Enum("open", "closed", "pending", name="positionstatus", native_enum=False, length=32)
event_type_enum = sa.Enum(
    "market_snapshot",
    "opportunity_published",
    "decision_proposed",
    "decision_executed",
    "decision_blocked",
    "learning_applied",
    name="eventtype",
    native_enum=False,
    length=48,
)
user_type_enum = sa.Enum(
    "investor",
    "family_office",
    "developer",
    "proptech",
    "other",
    name="usertype",
    native_enum=False,
    length=32,
)
memory_type_enum = sa.Enum(
    "thesis",
    "outcome",
    "mistake",
    "counterfactual",
    "market_pattern",
    name="memorytype",
    native_enum=False,
    length=32,
)
learning_signal_type_enum = sa.Enum(
    "conviction_calibration",
    "thesis_score",
    "risk_discipline",
    "strategy_shift",
    "market_pattern",
    name="learningsignaltype",
    native_enum=False,
    length=32,
)
macro_scenario_name_enum = sa.Enum(
    "baseline",
    "upside",
    "downside",
    "stress",
    name="macroscenarioname",
    native_enum=False,
    length=32,
)


def upgrade() -> None:
    op.create_table(
        "cities",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("code", city_code_enum, nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("country", sa.String(length=120), nullable=False),
        sa.Column("currency", currency_code_enum, nullable=False),
        sa.Column("timezone", sa.String(length=64), nullable=False),
        sa.Column("macro_profile", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("zoning_profile", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("transaction_profile", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("demand_profile", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("risk_profile", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("neighborhood_taxonomy", postgresql.ARRAY(sa.String(length=120)), nullable=False),
        sa.Column("property_types", postgresql.ARRAY(sa.String(length=64)), nullable=False),
        sa.Column("benchmark_profile", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("simulation_profile", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("strategic_notes", postgresql.ARRAY(sa.String(length=300)), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code"),
    )
    op.create_table(
        "simulation_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("city_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("cycle_date", sa.Date(), nullable=False),
        sa.Column("status", simulation_status_enum, nullable=False),
        sa.Column("random_seed", sa.Integer(), nullable=True),
        sa.Column("config_snapshot", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("metrics_snapshot", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["city_id"], ["cities.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_simulation_runs_city_cycle_date", "simulation_runs", ["city_id", "cycle_date"], unique=False)
    op.create_table(
        "city_neighborhoods",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("city_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("slug", sa.String(length=140), nullable=False),
        sa.Column("district", sa.String(length=120), nullable=True),
        sa.Column("demand_score", sa.Numeric(precision=5, scale=4), nullable=False),
        sa.Column("supply_constraint_score", sa.Numeric(precision=5, scale=4), nullable=False),
        sa.Column("liquidity_score", sa.Numeric(precision=5, scale=4), nullable=False),
        sa.Column("regulatory_friction_score", sa.Numeric(precision=5, scale=4), nullable=False),
        sa.Column("price_index", sa.Numeric(precision=8, scale=4), nullable=False),
        sa.Column("rent_growth_bias", sa.Numeric(precision=8, scale=4), nullable=False),
        sa.Column("development_intensity", sa.Numeric(precision=5, scale=4), nullable=False),
        sa.Column("primary_asset_types", postgresql.ARRAY(sa.String(length=32)), nullable=False),
        sa.Column("demand_drivers", postgresql.ARRAY(sa.String(length=120)), nullable=False),
        sa.Column("risk_notes", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["city_id"], ["cities.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("city_id", "slug", name="uq_city_neighborhoods_city_slug"),
    )
    op.create_index(
        "ix_city_neighborhoods_city_scores",
        "city_neighborhoods",
        ["city_id", "demand_score", "supply_constraint_score"],
        unique=False,
    )
    op.create_table(
        "city_asset_rules",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("city_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("asset_type", asset_type_enum, nullable=False),
        sa.Column("acquisition_friction_score", sa.Numeric(precision=5, scale=4), nullable=False),
        sa.Column("zoning_friction_score", sa.Numeric(precision=5, scale=4), nullable=False),
        sa.Column("transaction_tax_rate", sa.Numeric(precision=8, scale=4), nullable=False),
        sa.Column("closing_days_min", sa.Integer(), nullable=False),
        sa.Column("closing_days_max", sa.Integer(), nullable=False),
        sa.Column("base_yield_min", sa.Numeric(precision=8, scale=4), nullable=False),
        sa.Column("base_yield_max", sa.Numeric(precision=8, scale=4), nullable=False),
        sa.Column("appreciation_min", sa.Numeric(precision=8, scale=4), nullable=False),
        sa.Column("appreciation_max", sa.Numeric(precision=8, scale=4), nullable=False),
        sa.Column("liquidity_baseline", sa.Numeric(precision=5, scale=4), nullable=False),
        sa.Column("risk_baseline", sa.Numeric(precision=5, scale=4), nullable=False),
        sa.Column("leverage_max", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("renovation_uplift", sa.Numeric(precision=8, scale=4), nullable=False),
        sa.Column("regulatory_notes", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["city_id"], ["cities.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("city_id", "asset_type", name="uq_city_asset_rules_city_asset_type"),
    )
    op.create_index("ix_city_asset_rules_city_asset_type", "city_asset_rules", ["city_id", "asset_type"], unique=False)
    op.create_table(
        "city_macro_scenarios",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("city_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", macro_scenario_name_enum, nullable=False),
        sa.Column("interest_rate_pressure", sa.Numeric(precision=5, scale=4), nullable=False),
        sa.Column("capital_availability", sa.Numeric(precision=5, scale=4), nullable=False),
        sa.Column("construction_cost_pressure", sa.Numeric(precision=5, scale=4), nullable=False),
        sa.Column("employment_momentum", sa.Numeric(precision=5, scale=4), nullable=False),
        sa.Column("political_risk", sa.Numeric(precision=5, scale=4), nullable=False),
        sa.Column("currency_volatility", sa.Numeric(precision=5, scale=4), nullable=False),
        sa.Column("demand_multiplier", sa.Numeric(precision=6, scale=4), nullable=False),
        sa.Column("supply_pressure", sa.Numeric(precision=5, scale=4), nullable=False),
        sa.Column("probability_weight", sa.Numeric(precision=5, scale=4), nullable=False),
        sa.Column("scenario_notes", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["city_id"], ["cities.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("city_id", "name", name="uq_city_macro_scenarios_city_name"),
    )
    op.create_index(
        "ix_city_macro_scenarios_city_probability",
        "city_macro_scenarios",
        ["city_id", "probability_weight"],
        unique=False,
    )
    op.create_table(
        "market_snapshots",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("city_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("simulation_run_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("snapshot_date", sa.Date(), nullable=False),
        sa.Column("macro_indicators", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("supply_signals", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("demand_signals", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("benchmark_return", sa.Numeric(precision=12, scale=4), nullable=True),
        sa.Column("volatility_index", sa.Numeric(precision=12, scale=4), nullable=True),
        sa.Column("data_freshness_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["city_id"], ["cities.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["simulation_run_id"], ["simulation_runs.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_market_snapshots_city_snapshot_date", "market_snapshots", ["city_id", "snapshot_date"], unique=False)
    op.create_table(
        "agents",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("city_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("external_id", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("strategy_type", strategy_type_enum, nullable=False),
        sa.Column("base_currency", currency_code_enum, nullable=False),
        sa.Column("starting_capital", sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column("current_capital", sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column("risk_tolerance", sa.Numeric(precision=5, scale=4), nullable=False),
        sa.Column("leverage_limit", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("hold_period_days", sa.Integer(), nullable=False),
        sa.Column("profile", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("target_asset_types", postgresql.ARRAY(sa.String(length=32)), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["city_id"], ["cities.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("city_id", "external_id", name="uq_agents_city_external_id"),
    )
    op.create_index("ix_agents_city_strategy", "agents", ["city_id", "strategy_type"], unique=False)
    op.create_table(
        "asset_opportunities",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("city_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("neighborhood_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("simulation_run_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("external_ref", sa.String(length=128), nullable=False),
        sa.Column("title", sa.String(length=240), nullable=False),
        sa.Column("asset_type", asset_type_enum, nullable=False),
        sa.Column("neighborhood", sa.String(length=120), nullable=True),
        sa.Column("currency", currency_code_enum, nullable=False),
        sa.Column("asking_price", sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column("projected_yield", sa.Numeric(precision=8, scale=4), nullable=True),
        sa.Column("projected_appreciation", sa.Numeric(precision=8, scale=4), nullable=True),
        sa.Column("liquidity_score", sa.Numeric(precision=5, scale=4), nullable=True),
        sa.Column("risk_score", sa.Numeric(precision=5, scale=4), nullable=True),
        sa.Column("opportunity_score", sa.Numeric(precision=6, scale=4), nullable=True),
        sa.Column("zoning_flags", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("opportunity_factors", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("availability_window", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["city_id"], ["cities.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["neighborhood_id"], ["city_neighborhoods.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["simulation_run_id"], ["simulation_runs.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("city_id", "external_ref", name="uq_asset_opportunities_city_external_ref"),
    )
    op.create_index("ix_asset_opportunities_city_asset_type", "asset_opportunities", ["city_id", "asset_type"], unique=False)
    op.create_index(
        "ix_asset_opportunities_city_opportunity_score",
        "asset_opportunities",
        ["city_id", "opportunity_score"],
        unique=False,
    )
    op.create_table(
        "portfolios",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("agent_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("cash_balance", sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column("deployed_capital", sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column("current_value", sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column("realized_pnl", sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column("unrealized_pnl", sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column("performance_score", sa.Numeric(precision=6, scale=4), nullable=True),
        sa.Column("decision_quality_score", sa.Numeric(precision=6, scale=4), nullable=True),
        sa.Column("as_of", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["agent_id"], ["agents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("agent_id", name="uq_portfolios_agent_id"),
    )
    op.create_table(
        "portfolio_positions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("portfolio_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("opportunity_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("asset_type", asset_type_enum, nullable=False),
        sa.Column("asset_name", sa.String(length=240), nullable=False),
        sa.Column("acquisition_price", sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column("current_value", sa.Numeric(precision=18, scale=2), nullable=False),
        sa.Column("units", sa.Numeric(precision=18, scale=4), nullable=False),
        sa.Column("status", position_status_enum, nullable=False),
        sa.Column("position_details", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("acquired_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("disposed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["opportunity_id"], ["asset_opportunities.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["portfolio_id"], ["portfolios.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_portfolio_positions_portfolio_status", "portfolio_positions", ["portfolio_id", "status"], unique=False)
    op.create_table(
        "decisions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("simulation_run_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("city_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("agent_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("opportunity_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("action", decision_action_enum, nullable=False),
        sa.Column("status", decision_status_enum, nullable=False),
        sa.Column("conviction_score", sa.Numeric(precision=5, scale=4), nullable=False),
        sa.Column("risk_score", sa.Numeric(precision=5, scale=4), nullable=True),
        sa.Column("expected_upside", sa.Numeric(precision=8, scale=4), nullable=True),
        sa.Column("expected_holding_days", sa.Integer(), nullable=True),
        sa.Column("rationale_summary", sa.Text(), nullable=False),
        sa.Column("factor_weights", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("guardrail_report", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("blocked_reason", sa.Text(), nullable=True),
        sa.Column("executed_price", sa.Numeric(precision=18, scale=2), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["agent_id"], ["agents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["city_id"], ["cities.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["opportunity_id"], ["asset_opportunities.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["simulation_run_id"], ["simulation_runs.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_decisions_agent_created_at", "decisions", ["agent_id", "created_at"], unique=False)
    op.create_index("ix_decisions_city_action_status", "decisions", ["city_id", "action", "status"], unique=False)
    op.create_table(
        "agent_memories",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("agent_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("decision_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("memory_type", memory_type_enum, nullable=False),
        sa.Column("thesis", sa.Text(), nullable=False),
        sa.Column("outcome_summary", sa.Text(), nullable=True),
        sa.Column("confidence_at_decision", sa.Numeric(precision=5, scale=4), nullable=True),
        sa.Column("expected_return", sa.Numeric(precision=8, scale=4), nullable=True),
        sa.Column("realized_return", sa.Numeric(precision=8, scale=4), nullable=True),
        sa.Column("tags", postgresql.ARRAY(sa.String(length=64)), nullable=False),
        sa.Column("memory_payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["agent_id"], ["agents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["decision_id"], ["decisions.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_agent_memories_agent_memory_type", "agent_memories", ["agent_id", "memory_type"], unique=False)
    op.create_table(
        "agent_learning_signals",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("agent_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("memory_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("signal_type", learning_signal_type_enum, nullable=False),
        sa.Column("score", sa.Numeric(precision=8, scale=4), nullable=False),
        sa.Column("source", sa.String(length=120), nullable=False),
        sa.Column("feature_vector", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("applied_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["agent_id"], ["agents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["memory_id"], ["agent_memories.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_agent_learning_signals_agent_signal_type",
        "agent_learning_signals",
        ["agent_id", "signal_type"],
        unique=False,
    )
    op.create_table(
        "simulation_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("simulation_run_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("city_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("agent_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("decision_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("event_type", event_type_enum, nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["agent_id"], ["agents.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["city_id"], ["cities.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["decision_id"], ["decisions.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["simulation_run_id"], ["simulation_runs.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_simulation_events_city_occurred_at", "simulation_events", ["city_id", "occurred_at"], unique=False)
    op.create_index("ix_simulation_events_run_event_type", "simulation_events", ["simulation_run_id", "event_type"], unique=False)
    op.create_table(
        "waitlist_users",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("user_type", user_type_enum, nullable=False),
        sa.Column("use_case_interest", sa.Text(), nullable=False),
        sa.Column("firm_name", sa.String(length=160), nullable=True),
        sa.Column("geography_interest", sa.String(length=160), nullable=True),
        sa.Column("ticket_size", sa.String(length=64), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )


def downgrade() -> None:
    op.drop_table("waitlist_users")
    op.drop_index("ix_simulation_events_run_event_type", table_name="simulation_events")
    op.drop_index("ix_simulation_events_city_occurred_at", table_name="simulation_events")
    op.drop_table("simulation_events")
    op.drop_index("ix_agent_learning_signals_agent_signal_type", table_name="agent_learning_signals")
    op.drop_table("agent_learning_signals")
    op.drop_index("ix_agent_memories_agent_memory_type", table_name="agent_memories")
    op.drop_table("agent_memories")
    op.drop_index("ix_decisions_city_action_status", table_name="decisions")
    op.drop_index("ix_decisions_agent_created_at", table_name="decisions")
    op.drop_table("decisions")
    op.drop_index("ix_portfolio_positions_portfolio_status", table_name="portfolio_positions")
    op.drop_table("portfolio_positions")
    op.drop_table("portfolios")
    op.drop_index("ix_asset_opportunities_city_opportunity_score", table_name="asset_opportunities")
    op.drop_index("ix_asset_opportunities_city_asset_type", table_name="asset_opportunities")
    op.drop_table("asset_opportunities")
    op.drop_index("ix_agents_city_strategy", table_name="agents")
    op.drop_table("agents")
    op.drop_index("ix_market_snapshots_city_snapshot_date", table_name="market_snapshots")
    op.drop_table("market_snapshots")
    op.drop_index("ix_simulation_runs_city_cycle_date", table_name="simulation_runs")
    op.drop_index("ix_city_macro_scenarios_city_probability", table_name="city_macro_scenarios")
    op.drop_table("city_macro_scenarios")
    op.drop_index("ix_city_asset_rules_city_asset_type", table_name="city_asset_rules")
    op.drop_table("city_asset_rules")
    op.drop_index("ix_city_neighborhoods_city_scores", table_name="city_neighborhoods")
    op.drop_table("city_neighborhoods")
    op.drop_table("simulation_runs")
    op.drop_table("cities")
