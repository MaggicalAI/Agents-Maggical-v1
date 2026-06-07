# Decision Engine

## Purpose

The decision engine turns each daily city cycle into a structured investment process:

- score opportunities for each investor persona
- choose the strongest candidate per agent
- enforce guardrails before execution
- resolve competition for the same asset
- persist decisions, rationale, memories, and learning signals

The engine is deterministic and explainable in MVP. An LLM reasoning adapter can later enrich the rationale and strategy hypothesis layer without changing the database contract.

## Services

### `OpportunityScoringService`

Ranks opportunities per agent using:

- projected yield
- projected appreciation
- liquidity
- risk alignment
- persona strategy fit
- city market fit

Output:

- recommended action
- conviction score
- expected upside
- factor weights
- rationale summary

### `GuardrailService`

Checks every candidate against hard and soft constraints.

Hard checks:

- city asset type is enabled
- capital required fits cash plus leverage
- position concentration stays within limit
- risk does not exceed persona threshold
- market data is fresh

Soft checks:

- asset fits the persona mandate
- conviction clears execution threshold

### `ConflictResolutionService`

When multiple agents target the same acquisition opportunity, the winner is selected by:

1. conviction score
2. strategy fit score
3. current capital

Losing candidates are stored as expired decisions with a reason, which keeps the simulation auditable.

### `LearningSignalService`

Every decision creates:

- an `agent_memories` row with thesis and context
- an `agent_learning_signals` row with structured feedback

This gives agents durable memory and gives future ML models clean training and calibration inputs.

## Current Status

The current engine is a realistic rules-and-scoring system. The next intelligence layer should add an LLM adapter that returns structured strategy analysis while keeping raw chain-of-thought private.
