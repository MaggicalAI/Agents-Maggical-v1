# PostgreSQL Data Architecture

## Why PostgreSQL Is Core To The MVP

The platform needs a database that can do more than store rows. It needs to support:

- durable simulation history
- agent memory and learning inputs
- explainable decision traces
- replay and audit of prior runs
- flexible city-specific data models

PostgreSQL is a strong fit because we can combine:

- relational integrity for core entities
- `JSONB` for evolving market and reasoning payloads
- strong indexing for live dashboards and analytics

## Data Domains

### 1. City state

Stored in `cities` and `market_snapshots`.

Purpose:

- hold canonical city configuration
- store macro, zoning, transaction, demand, and risk logic
- store neighborhood taxonomy, property types, benchmarks, and simulation defaults
- store normalized neighborhood behavior in `city_neighborhoods`
- store asset-specific transaction economics in `city_asset_rules`
- store market regimes in `city_macro_scenarios`
- snapshot evolving market conditions by daily cycle

### 2. Simulation execution

Stored in `simulation_runs` and `simulation_events`.

Purpose:

- track each city run by day
- replay what happened in sequence
- support live frontend streaming and post-run audit

### 3. Agent state

Stored in `agents`, `portfolios`, and `portfolio_positions`.

Purpose:

- define investor personas
- track current capital and exposure
- model evolving holdings and PnL

### 4. Opportunity universe

Stored in `asset_opportunities`, linked back to `city_neighborhoods` when available.

Purpose:

- represent the daily investable inventory
- keep structured scores, pricing, yield, zoning, and risk information
- allow competition between agents on the same asset
- preserve which city submarket generated each opportunity

### 5. Decision intelligence

Stored in `decisions`.

Purpose:

- capture action proposals and outcomes
- store conviction, risk, expected upside, rationale summary, and guardrail results
- give the dashboard a clean live decision stream

### 6. Learning memory

Stored in `agent_memories` and `agent_learning_signals`.

Purpose:

- persist theses and outcomes
- measure expected versus realized performance
- record calibration and strategy-shift signals
- feed future model tuning and retrieval

### 7. Product and GTM data

Stored in `waitlist_users`.

Purpose:

- capture launch interest
- segment users by type and use case

## Why This Structure Helps Agents Learn

The learning loop is intentionally split into two layers:

### Memory layer

`agent_memories` stores what the agent believed, why it acted, and what happened later.

### Signal layer

`agent_learning_signals` stores computed feedback such as:

- conviction was too high for low-quality assets
- a strategy performs better in one city than another
- certain market patterns correlate with failed land purchases

This keeps raw history separate from interpreted learning so we can improve the ML layer later without losing original evidence.

## Recommended Query Patterns

The schema is indexed for likely MVP access paths:

- latest city activity by `simulation_events.city_id + occurred_at`
- top opportunities by `asset_opportunities.city_id + opportunity_score`
- agent history by `decisions.agent_id + created_at`
- strategy comparisons by `agents.city_id + strategy_type`
- neighborhood scans by `city_neighborhoods.city_id + demand_score + supply_constraint_score`
- asset rule lookup by `city_asset_rules.city_id + asset_type`
- macro regime selection by `city_macro_scenarios.city_id + probability_weight`

## Near-Term Next Steps

After this schema foundation, the next strong backend steps are:

1. build deeper research-backed city profiles and replace first-pass assumptions
2. strengthen guardrail evaluation and conflict resolution inside simulation ticks
3. add a live event stream endpoint for dashboard playback
4. add retention and archiving policy for historical simulation runs
