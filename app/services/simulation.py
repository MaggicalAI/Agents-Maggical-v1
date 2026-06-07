from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
import random

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.db.models import (
    AgentLearningSignal,
    AgentProfile,
    AssetOpportunity,
    CityMacroScenario,
    CityModel,
    DecisionAction,
    DecisionResult,
    DecisionStatus,
    EventType,
    MarketSnapshot,
    PortfolioState,
    SimulationEvent,
    SimulationRun,
    SimulationStatus,
)
from app.services.decision_engine import (
    ConflictResolution,
    ConflictResolutionService,
    DecisionCandidate,
    GuardrailService,
    OpportunityEvaluation,
    OpportunityScoringService,
)
from app.services.learning import LearningSignalService


class SimulationService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.scoring_service = OpportunityScoringService()
        self.guardrail_service = GuardrailService()
        self.conflict_service = ConflictResolutionService()
        self.learning_service = LearningSignalService()

    def tick_city(self, city: CityModel, cycle_date: date | None = None) -> SimulationRun:
        effective_date = cycle_date or date.today()
        rng = random.Random(f"{city.code.value}-{effective_date.isoformat()}")
        run = SimulationRun(
            city_id=city.id,
            cycle_date=effective_date,
            status=SimulationStatus.RUNNING,
            random_seed=rng.randint(1, 1_000_000),
            config_snapshot={
                "city": city.code.value,
                "currency": city.currency.value,
                "daily_cycle": effective_date.isoformat(),
            },
            metrics_snapshot={},
            started_at=datetime.now(timezone.utc),
        )
        self.session.add(run)
        self.session.flush()

        snapshot = self._create_market_snapshot(city, run, effective_date, rng)
        opportunities = self._load_opportunities(city)
        agents = self._load_agents(city)

        if not opportunities or not agents:
            run.metrics_snapshot = {"decision_count": 0, "reason": "No agents or opportunities available"}
            run.status = SimulationStatus.COMPLETED
            run.ended_at = datetime.now(timezone.utc)
            self.session.commit()
            self.session.refresh(run)
            return run

        candidates = self._build_candidates(city, snapshot, agents, opportunities)
        conflicts = self.conflict_service.resolve(candidates)

        decision_count = 0
        for candidate in candidates:
            self._persist_candidate_decision(city, run, candidate, conflicts)
            decision_count += 1

        run.metrics_snapshot = self._build_run_metrics(city)
        run.metrics_snapshot["decision_count"] = decision_count
        run.metrics_snapshot["conflict_loser_count"] = len(conflicts.losers)
        run.status = SimulationStatus.COMPLETED
        run.ended_at = datetime.now(timezone.utc)
        self.session.commit()
        self.session.refresh(run)
        return run

    def _create_market_snapshot(
        self,
        city: CityModel,
        run: SimulationRun,
        cycle_date: date,
        rng: random.Random,
    ) -> MarketSnapshot:
        scenario = self._select_macro_scenario(city, rng)
        macro_indicators = self._macro_indicators_from_scenario(scenario, rng)
        supply_signals = self._supply_signals_from_city(city, scenario, rng)
        demand_signals = self._demand_signals_from_city(city, scenario, rng)
        snapshot = MarketSnapshot(
            city_id=city.id,
            simulation_run_id=run.id,
            snapshot_date=cycle_date,
            macro_indicators=macro_indicators,
            supply_signals=supply_signals,
            demand_signals=demand_signals,
            benchmark_return=self._benchmark_return_from_scenario(scenario, rng),
            volatility_index=self._volatility_from_scenario(scenario, rng),
            data_freshness_at=datetime.now(timezone.utc),
        )
        self.session.add(snapshot)
        self.session.flush()

        event = SimulationEvent(
            simulation_run_id=run.id,
            city_id=city.id,
            event_type=EventType.MARKET_SNAPSHOT,
            occurred_at=datetime.now(timezone.utc),
            payload={
                "snapshot_date": cycle_date.isoformat(),
                "macro_indicators": snapshot.macro_indicators,
                "macro_scenario": scenario.name.value if scenario else "synthetic",
            },
        )
        self.session.add(event)
        return snapshot

    def _select_macro_scenario(self, city: CityModel, rng: random.Random) -> CityMacroScenario | None:
        scenarios = [scenario for scenario in city.macro_scenarios if scenario.is_active]
        if not scenarios:
            return None

        threshold = Decimal(str(rng.random()))
        cumulative = Decimal("0.0000")
        for scenario in sorted(scenarios, key=lambda item: item.name.value):
            cumulative += scenario.probability_weight
            if threshold <= cumulative:
                return scenario
        return scenarios[-1]

    def _macro_indicators_from_scenario(
        self,
        scenario: CityMacroScenario | None,
        rng: random.Random,
    ) -> dict[str, float | str]:
        if scenario is None:
            return {
                "interest_rate_pressure": round(rng.uniform(0.25, 0.85), 4),
                "capital_availability": round(rng.uniform(0.30, 0.92), 4),
                "construction_cost_pressure": round(rng.uniform(0.28, 0.88), 4),
                "scenario": "synthetic",
            }
        return {
            "interest_rate_pressure": self._jitter(scenario.interest_rate_pressure, rng),
            "capital_availability": self._jitter(scenario.capital_availability, rng),
            "construction_cost_pressure": self._jitter(scenario.construction_cost_pressure, rng),
            "employment_momentum": self._jitter(scenario.employment_momentum, rng),
            "political_risk": self._jitter(scenario.political_risk, rng),
            "currency_volatility": self._jitter(scenario.currency_volatility, rng),
            "scenario": scenario.name.value,
        }

    def _supply_signals_from_city(
        self,
        city: CityModel,
        scenario: CityMacroScenario | None,
        rng: random.Random,
    ) -> dict[str, float]:
        neighborhoods = [neighborhood for neighborhood in city.neighborhoods if neighborhood.is_active]
        avg_constraint = self._average([item.supply_constraint_score for item in neighborhoods], Decimal("0.6000"))
        supply_pressure = scenario.supply_pressure if scenario else Decimal("0.6000")
        base_tightness = (avg_constraint * Decimal("0.55")) + (supply_pressure * Decimal("0.45"))
        return {
            "land_supply": self._jitter(Decimal("1.0000") - base_tightness + Decimal("0.0800"), rng),
            "residential_supply": self._jitter(Decimal("1.0000") - base_tightness + Decimal("0.0200"), rng),
            "rental_supply": self._jitter(Decimal("1.0000") - base_tightness, rng),
            "commercial_supply": self._jitter(Decimal("1.0000") - base_tightness + Decimal("0.0600"), rng),
            "industrial_supply": self._jitter(Decimal("1.0000") - base_tightness + Decimal("0.1000"), rng),
            "mixed_use_supply": self._jitter(Decimal("1.0000") - base_tightness + Decimal("0.0300"), rng),
        }

    def _demand_signals_from_city(
        self,
        city: CityModel,
        scenario: CityMacroScenario | None,
        rng: random.Random,
    ) -> dict[str, float]:
        neighborhoods = [neighborhood for neighborhood in city.neighborhoods if neighborhood.is_active]
        avg_demand = self._average([item.demand_score for item in neighborhoods], Decimal("0.6500"))
        demand_multiplier = scenario.demand_multiplier if scenario else Decimal("1.0000")
        base_demand = min(Decimal("1.0000"), avg_demand * demand_multiplier)
        return {
            "land_demand": self._jitter(base_demand - Decimal("0.0700"), rng),
            "residential_demand": self._jitter(base_demand + Decimal("0.0300"), rng),
            "rental_demand": self._jitter(base_demand + Decimal("0.0500"), rng),
            "commercial_demand": self._jitter(base_demand - Decimal("0.0300"), rng),
            "industrial_demand": self._jitter(base_demand - Decimal("0.0100"), rng),
            "mixed_use_demand": self._jitter(base_demand + Decimal("0.0100"), rng),
            "office_recovery": self._jitter(base_demand - Decimal("0.0800"), rng),
            "logistics_demand": self._jitter(base_demand, rng),
        }

    def _benchmark_return_from_scenario(self, scenario: CityMacroScenario | None, rng: random.Random) -> Decimal:
        if scenario is None:
            return Decimal(f"{rng.uniform(-0.02, 0.06):.4f}")
        return ((scenario.demand_multiplier - Decimal("1.0000")) * Decimal("0.1800") + Decimal("0.0300")).quantize(
            Decimal("0.0001")
        )

    def _volatility_from_scenario(self, scenario: CityMacroScenario | None, rng: random.Random) -> Decimal:
        if scenario is None:
            return Decimal(f"{rng.uniform(0.12, 0.44):.4f}")
        volatility = (
            scenario.interest_rate_pressure * Decimal("0.28")
            + scenario.political_risk * Decimal("0.32")
            + scenario.currency_volatility * Decimal("0.20")
            + scenario.construction_cost_pressure * Decimal("0.20")
        )
        return volatility.quantize(Decimal("0.0001"))

    def _jitter(self, value: Decimal, rng: random.Random, width: Decimal = Decimal("0.0350")) -> float:
        jittered = value + Decimal(f"{rng.uniform(-float(width), float(width)):.4f}")
        clamped = min(Decimal("1.0000"), max(Decimal("0.0000"), jittered))
        return float(clamped.quantize(Decimal("0.0001")))

    def _average(self, values: list[Decimal], fallback: Decimal) -> Decimal:
        if not values:
            return fallback
        return sum(values, Decimal("0.0000")) / Decimal(len(values))

    def _build_candidates(
        self,
        city: CityModel,
        snapshot: MarketSnapshot,
        agents: list[AgentProfile],
        opportunities: list[AssetOpportunity],
    ) -> list[DecisionCandidate]:
        candidates: list[DecisionCandidate] = []
        for agent in agents:
            ranked = self.scoring_service.rank_for_agent(agent, opportunities, snapshot)
            candidate = self._select_candidate(city, snapshot, agent, ranked)
            if candidate is not None:
                candidates.append(candidate)
        return candidates

    def _select_candidate(
        self,
        city: CityModel,
        snapshot: MarketSnapshot,
        agent: AgentProfile,
        evaluations: list[OpportunityEvaluation],
    ) -> DecisionCandidate | None:
        if not evaluations:
            return None

        first_blocked: DecisionCandidate | None = None
        for evaluation in evaluations:
            guardrails = self.guardrail_service.evaluate(city, agent, evaluation, snapshot)
            candidate = DecisionCandidate(agent=agent, evaluation=evaluation, guardrails=guardrails)
            if guardrails.allowed:
                return candidate
            if first_blocked is None:
                first_blocked = candidate
        return first_blocked

    def _persist_candidate_decision(
        self,
        city: CityModel,
        run: SimulationRun,
        candidate: DecisionCandidate,
        conflicts: ConflictResolution,
    ) -> None:
        agent = candidate.agent
        evaluation = candidate.evaluation
        opportunity = evaluation.opportunity
        status = self._decision_status(candidate, conflicts)
        blocked_reason = self._blocked_reason(candidate, conflicts)
        executed_price = opportunity.asking_price if status == DecisionStatus.EXECUTED else None
        decision = DecisionResult(
            simulation_run_id=run.id,
            city_id=city.id,
            agent_id=agent.id,
            opportunity_id=opportunity.id,
            action=evaluation.action,
            status=status,
            conviction_score=evaluation.conviction_score,
            risk_score=evaluation.risk_score,
            expected_upside=evaluation.expected_upside,
            expected_holding_days=agent.hold_period_days,
            rationale_summary=evaluation.rationale_summary,
            factor_weights=evaluation.factor_weights,
            guardrail_report=candidate.guardrails.as_payload(),
            blocked_reason=blocked_reason,
            executed_price=executed_price,
            resolved_at=datetime.now(timezone.utc) if status != DecisionStatus.PROPOSED else None,
        )
        self.session.add(decision)
        self.session.flush()

        memory = self.learning_service.build_memory(agent, opportunity, decision)
        self.session.add(memory)
        self.session.flush()

        learning_signal = self.learning_service.build_signal(agent, memory, decision)
        self.session.add(learning_signal)
        self._apply_portfolio_effects(agent, agent.portfolio, opportunity, decision)
        self.session.add(
            SimulationEvent(
                simulation_run_id=run.id,
                city_id=city.id,
                agent_id=agent.id,
                decision_id=decision.id,
                event_type=self._decision_event_type(status),
                occurred_at=datetime.now(timezone.utc),
                payload={
                    "action": evaluation.action.value,
                    "status": status.value,
                    "conviction_score": float(evaluation.conviction_score),
                    "risk_score": float(evaluation.risk_score),
                    "expected_upside": float(evaluation.expected_upside),
                    "opportunity_id": str(opportunity.id),
                    "blocked_reason": blocked_reason,
                },
            )
        )

    def _decision_status(
        self,
        candidate: DecisionCandidate,
        conflicts: ConflictResolution,
    ) -> DecisionStatus:
        if not candidate.guardrails.allowed:
            return DecisionStatus.BLOCKED
        if candidate.agent.id.hex in conflicts.losers:
            return DecisionStatus.EXPIRED
        if candidate.evaluation.action == DecisionAction.INVESTIGATE:
            return DecisionStatus.PROPOSED
        if candidate.evaluation.action == DecisionAction.HOLD:
            return DecisionStatus.PROPOSED
        if candidate.evaluation.conviction_score >= Decimal("0.6200"):
            return DecisionStatus.EXECUTED
        return DecisionStatus.PROPOSED

    def _blocked_reason(
        self,
        candidate: DecisionCandidate,
        conflicts: ConflictResolution,
    ) -> str | None:
        if not candidate.guardrails.allowed:
            return candidate.guardrails.blocked_reason
        if candidate.agent.id.hex in conflicts.losers:
            return conflicts.losers[candidate.agent.id.hex]
        return None

    def _apply_portfolio_effects(
        self,
        agent: AgentProfile,
        portfolio: PortfolioState | None,
        opportunity: AssetOpportunity,
        decision: DecisionResult,
    ) -> None:
        if portfolio is None:
            return

        upside_boost = (decision.expected_upside or Decimal("0.0000")) * Decimal("200")
        if decision.status == DecisionStatus.EXECUTED and decision.action in {DecisionAction.BUY, DecisionAction.LEASE, DecisionAction.RENOVATE}:
            required_fraction = {
                DecisionAction.BUY: Decimal("0.18"),
                DecisionAction.LEASE: Decimal("0.06"),
                DecisionAction.RENOVATE: Decimal("0.10"),
            }[decision.action]
            deployed_increment = min(opportunity.asking_price * required_fraction, portfolio.cash_balance)
            portfolio.cash_balance = (portfolio.cash_balance - deployed_increment).quantize(Decimal("0.01"))
            portfolio.deployed_capital = (portfolio.deployed_capital + deployed_increment).quantize(Decimal("0.01"))
            portfolio.current_value = (portfolio.current_value + upside_boost).quantize(Decimal("0.01"))
            agent.current_capital = portfolio.cash_balance
        elif decision.status == DecisionStatus.BLOCKED:
            portfolio.current_value = (portfolio.current_value - Decimal("15.00")).quantize(Decimal("0.01"))
        elif decision.status == DecisionStatus.EXPIRED:
            portfolio.current_value = (portfolio.current_value - Decimal("5.00")).quantize(Decimal("0.01"))
        else:
            portfolio.current_value = (portfolio.current_value + Decimal("25.00")).quantize(Decimal("0.01"))

        portfolio.unrealized_pnl = (portfolio.current_value - portfolio.cash_balance - portfolio.deployed_capital).quantize(
            Decimal("0.01")
        )
        portfolio.performance_score = min(
            Decimal("100.0000"),
            max(Decimal("0.0000"), (portfolio.performance_score or Decimal("50.0000")) + upside_boost / Decimal("100")),
        ).quantize(Decimal("0.0001"))
        quality_delta = Decimal("1.2500") if decision.status == DecisionStatus.EXECUTED else Decimal("-0.8000")
        portfolio.decision_quality_score = min(
            Decimal("100.0000"),
            max(Decimal("0.0000"), (portfolio.decision_quality_score or Decimal("50.0000")) + quality_delta),
        ).quantize(Decimal("0.0001"))
        portfolio.as_of = datetime.now(timezone.utc)

    def _load_agents(self, city: CityModel) -> list[AgentProfile]:
        stmt = (
            select(AgentProfile)
            .where(AgentProfile.city_id == city.id, AgentProfile.is_active.is_(True))
            .options(joinedload(AgentProfile.portfolio))
            .order_by(AgentProfile.external_id)
        )
        return list(self.session.scalars(stmt).unique())

    def _load_opportunities(self, city: CityModel) -> list[AssetOpportunity]:
        stmt = (
            select(AssetOpportunity)
            .where(AssetOpportunity.city_id == city.id, AssetOpportunity.is_active.is_(True))
            .order_by(AssetOpportunity.opportunity_score.desc(), AssetOpportunity.created_at.desc())
        )
        return list(self.session.scalars(stmt))

    def _decision_event_type(self, status: DecisionStatus) -> EventType:
        if status == DecisionStatus.EXECUTED:
            return EventType.DECISION_EXECUTED
        if status == DecisionStatus.BLOCKED:
            return EventType.DECISION_BLOCKED
        if status == DecisionStatus.EXPIRED:
            return EventType.DECISION_BLOCKED
        return EventType.DECISION_PROPOSED

    def _build_run_metrics(self, city: CityModel) -> dict[str, object]:
        portfolios = self._load_agents(city)
        values = [agent.portfolio.current_value for agent in portfolios if agent.portfolio is not None]
        performance = [agent.portfolio.performance_score for agent in portfolios if agent.portfolio and agent.portfolio.performance_score]
        quality = [
            agent.portfolio.decision_quality_score
            for agent in portfolios
            if agent.portfolio and agent.portfolio.decision_quality_score
        ]
        learning_signals = self.session.scalar(
            select(func.count(AgentLearningSignal.id))
            .join(AgentProfile, AgentProfile.id == AgentLearningSignal.agent_id)
            .where(AgentProfile.city_id == city.id)
        )
        average_value = sum(values, Decimal("0.00")) / Decimal(len(values) or 1)
        average_perf = sum(performance, Decimal("0.0000")) / Decimal(len(performance) or 1)
        average_quality = sum(quality, Decimal("0.0000")) / Decimal(len(quality) or 1)
        return {
            "average_portfolio_value": float(average_value.quantize(Decimal("0.01"))),
            "market_performance_score": float(average_perf.quantize(Decimal("0.0001"))),
            "decision_quality_score": float(average_quality.quantize(Decimal("0.0001"))),
            "learning_signal_count": int(learning_signals or 0),
        }
