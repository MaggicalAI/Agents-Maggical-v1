# AI Real Estate City Simulation MVP

## 1. Product Premise

Build a public-facing research simulation where users can:

- choose a city
- watch 100 AI investor agents simulate real estate decisions in real time
- compare top opportunities
- observe how autonomous agents reason about physical assets using realistic city logic

This is not a live execution engine in MVP. It is a realistic, high-fidelity simulation and research system designed for:

- real estate investors
- family offices
- developers
- proptech partners

## 2. Week-One MVP Goal

The week-one release should prove five things:

1. each city behaves as its own market model
2. 100 investor-persona agents can run per city on a daily market cycle
3. agents can autonomously choose among multiple real estate actions
4. users can watch decisions and compare opportunities through a frontend-ready API
5. the system records reasoning, outcomes, and learning signals for future improvement

## 3. Core Product Boundaries

### Included

- 3 city modules: New York, London, Tel Aviv
- 100 agents per city
- daily simulation cycle
- mixed agent competition and limited collaboration
- hybrid market data model
- API-first backend in FastAPI
- live event stream for frontend consumption
- user waitlist capture with email and interest

### Not Included in MVP

- real-world transaction execution
- brokerage integrations
- user trade controls
- parcel-level legal automation
- fully online model retraining

## 4. City Model Design

Each city is modeled as a complete market object with its own operating logic.

### Shared city model domains

- currency
- macro conditions
- zoning rules
- neighborhood taxonomy
- property types
- transaction friction
- demand patterns
- political and regulatory risk
- tax and cost assumptions
- acquisition velocity assumptions

### City-specific currencies

- New York: USD
- London: GBP
- Tel Aviv: ILS

### MVP city granularity

The simulation operates at city level, while opportunities can still carry neighborhood metadata internally. This keeps the user-facing experience simple while preserving realistic decision context.

## 5. Agent System

### Agent identity

Each agent is an independent investor persona with:

- a strategy profile
- random starting capital in city-local currency
- target asset preferences
- return expectations
- risk tolerance
- hold period preference
- leverage preference
- confidence style

### Why this structure

Independent personas are the most scalable and latency-friendly option for MVP because they avoid heavy inter-agent coordination loops while still allowing market competition.

### Recommended agent architecture

- 100 independent investor agents per city
- one city simulation engine per city
- one portfolio ledger per agent
- one market opportunity pool per city per cycle
- one event bus for streaming agent decisions

### Agent actions in MVP

- buy land
- buy residential property
- buy commercial property
- rent or lease
- renovate or improve asset
- hold
- sell
- investigate

## 6. Decision Engine Design

The decision engine should be split into three layers.

### 1. LLM reasoning layer

Responsible for:

- probabilistic deduction
- investment thesis generation
- tradeoff analysis
- scenario reasoning
- structured justification for actions

Important note:
Chain-of-thought should not be exposed directly as raw hidden reasoning in product APIs. Instead, store or return summarized decision rationale, confidence, and structured factors.

### 2. Deterministic rules layer

Responsible for:

- budget checks
- currency normalization
- city-specific asset constraints
- hard risk limits
- stale-data rejection
- invalid action rejection
- portfolio concentration limits

### 3. Learning and memory layer

Responsible for:

- storing prior decisions
- storing outcome snapshots
- comparing expected versus realized results
- updating persona-level preferences
- tracking successful and failed theses

For MVP, learning should be memory-driven and score-driven, not full online retraining.

## 7. Simulation Loop

### Cycle unit

- one daily market cycle per city

### Proposed flow

1. refresh city state
2. generate or ingest updated opportunity pool
3. filter opportunities per agent constraints
4. evaluate with rules layer
5. reason with LLM layer
6. select highest-conviction valid action
7. resolve conflicts between agents
8. update portfolio and cash ledgers
9. store memory and outcome expectations
10. publish events to frontend API stream

### Asset conflict rule

If multiple agents target the same asset:

- the highest conviction bid wins
- tie-break by strategy-fit score
- second tie-break by available capital
- unresolved ties can be randomized for realism

## 8. Realism Model

The product should feel as realistic as possible without blocking release.

### Advanced market mechanics to model in MVP

- financing and leverage assumptions
- taxes and fees
- time-to-close estimates
- occupancy and vacancy assumptions
- maintenance burden
- renovation cost and upside
- zoning fit or risk
- macro pressure by city
- regulatory friction

### Hybrid data approach

Use:

- real city-level market context and macro indicators
- synthetic but realistic opportunity inventory
- internally modeled transaction and demand rules

This is the best week-one tradeoff because it preserves realism without depending on fragile external data pipelines.

## 9. Guardrails

Guardrails must be a first-class system, not an afterthought.

### Hard guardrails

- no action above available capital plus allowed leverage
- no action when required market inputs are stale
- no purchase beyond concentration limit
- no invalid asset-action combination
- no action if city rule validation fails

### Soft guardrails

- minimum confidence threshold
- maximum volatility exposure
- cooldown after repeated poor outcomes
- investigation-first routing for ambiguous cases

### Governance outputs to expose

- why an action was allowed
- why an action was blocked
- what rule triggered the block

## 10. Outcome Metrics

The user asked for a small number of summary metrics instead of many fragmented ones.

### Recommended top-level metrics

#### 1. Market Performance Score

A normalized score combining:

- portfolio return
- realized and unrealized gains
- capital efficiency
- benchmark-relative performance

#### 2. Decision Quality Score

A normalized score combining:

- risk-adjusted return
- conviction accuracy
- thesis hit rate
- loss avoidance
- portfolio diversification quality

These two metrics are strong for MVP because they are intuitive for users and still grounded in real investment behavior.

### Supporting dashboard metrics

- total simulated AUM
- cash available
- deployed capital
- top opportunity score
- agent conviction
- risk score
- exposure by asset type
- exposure by city sector
- win rate by strategy
- investigation backlog

## 11. Dashboard Parameters

The dashboard should make the simulation legible, not just visually busy.

### Primary views

- city overview
- live decision stream
- top opportunities
- agent leaderboard
- market conditions panel
- portfolio summary

### City overview parameters

- city name
- simulation date
- currency
- agent count
- total capital
- deployed capital
- total market performance score
- total decision quality score
- macro trend snapshot

### Live decision stream parameters

- timestamp
- agent id
- agent strategy
- action
- asset type
- city
- conviction
- expected upside
- risk score
- short rationale
- status

### Opportunity card parameters

- opportunity id
- city
- neighborhood tag
- asset type
- estimated price
- projected yield
- projected appreciation
- liquidity estimate
- zoning or regulatory flag
- opportunity score
- current competing agents

### Agent profile parameters

- agent id
- strategy type
- starting capital
- current cash
- deployed capital
- active holdings
- return percentage
- decision quality score
- recent actions
- top thesis themes

## 12. Backend Architecture

### Recommended services for MVP

- `api`: FastAPI entrypoint
- `simulation`: daily cycle orchestration
- `city_models`: New York, London, Tel Aviv logic modules
- `agents`: persona definitions and decision pipeline
- `portfolio`: holdings, cash, PnL, exposure
- `opportunities`: synthetic inventory and scoring
- `guardrails`: validation and policy enforcement
- `memory`: decision memory and learning summaries
- `events`: live event publishing
- `users`: email and interest capture

### Scalability choice

For week one, the best scalability-latency tradeoff is:

- one async simulation loop per city
- batched agent evaluation inside each city cycle
- precomputed opportunity features
- structured LLM inputs and outputs
- event streaming through server-sent events or WebSocket-ready abstraction

This is simpler and more stable than fully peer-to-peer agents.

## 13. FastAPI API Surface

### Public read endpoints

- `GET /cities`
- `GET /cities/{city_id}`
- `GET /cities/{city_id}/summary`
- `GET /cities/{city_id}/agents`
- `GET /cities/{city_id}/opportunities`
- `GET /cities/{city_id}/decisions`
- `GET /cities/{city_id}/leaderboard`
- `GET /cities/{city_id}/stream`

### User capture endpoint

- `POST /users/waitlist`

### Internal or admin endpoints

- `POST /simulation/start`
- `POST /simulation/stop`
- `POST /simulation/tick`
- `GET /simulation/status`

## 14. Data Models To Define First

The first backend chunk should define these schemas:

- `CityModel`
- `AgentProfile`
- `AssetOpportunity`
- `DecisionRequest`
- `DecisionResult`
- `PortfolioState`
- `GuardrailResult`
- `MarketSnapshot`
- `SimulationEvent`
- `WaitlistUser`

## 15. What We Need To Research Deeply

Before city logic becomes credible, we need deeper research packs for each city covering:

- currency and macro conditions
- zoning rules
- neighborhood taxonomy
- property types
- transaction friction
- demand patterns
- political and regulatory risk

These should become city configuration modules, not loose notes.

## 16. Remaining Critical Product Questions

Only a few items still need explicit decisions before implementation gets too deep.

### A. User interest capture schema

Do you want waitlist users to submit only:

- email
- user type
- use case interest

Or should we also capture:

- firm name
- geography of interest
- ticket size

### B. Leverage model

Should leverage in MVP be:

- disabled
- fixed by city
- fixed by agent persona

### C. Opportunity inventory size per city per day

Recommended default:

- 250 to 500 opportunities per city per cycle

This is enough variety for 100 agents without creating unnecessary latency.

### D. Decision transparency level

Recommended product output:

- short rationale summary
- conviction score
- key factors

Not raw chain-of-thought.

## 17. Recommended First Build Chunk

The first engineering chunk should be:

- scaffold FastAPI project
- define core Pydantic schemas
- define city config modules
- define agent persona schema
- define simulation tick contract
- expose read-only mock endpoints

That gives us a stable backbone for the frontend and lets us add reasoning, memory, and live simulation incrementally.
