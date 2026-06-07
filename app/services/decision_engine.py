from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from typing import Iterable

from app.db.models import AgentProfile, AssetOpportunity, CityModel, DecisionAction, MarketSnapshot

ACQUISITION_ACTIONS = {
    DecisionAction.BUY,
    DecisionAction.LEASE,
    DecisionAction.RENOVATE,
}


@dataclass(frozen=True)
class OpportunityEvaluation:
    opportunity: AssetOpportunity
    action: DecisionAction
    conviction_score: Decimal
    risk_score: Decimal
    expected_upside: Decimal
    strategy_fit_score: Decimal
    market_fit_score: Decimal
    capital_required: Decimal
    factor_weights: dict[str, float]
    rationale_summary: str


@dataclass(frozen=True)
class GuardrailCheck:
    name: str
    passed: bool
    severity: str
    message: str


@dataclass(frozen=True)
class GuardrailResult:
    allowed: bool
    checks: tuple[GuardrailCheck, ...]

    @property
    def blocked_reason(self) -> str | None:
        failed_hard_checks = [check.message for check in self.checks if not check.passed and check.severity == "hard"]
        return "; ".join(failed_hard_checks) if failed_hard_checks else None

    def as_payload(self) -> dict[str, object]:
        return {
            "allowed": self.allowed,
            "checks": [
                {
                    "name": check.name,
                    "passed": check.passed,
                    "severity": check.severity,
                    "message": check.message,
                }
                for check in self.checks
            ],
        }


@dataclass(frozen=True)
class DecisionCandidate:
    agent: AgentProfile
    evaluation: OpportunityEvaluation
    guardrails: GuardrailResult


@dataclass(frozen=True)
class ConflictResolution:
    winners: frozenset[str]
    losers: dict[str, str]


class OpportunityScoringService:
    def rank_for_agent(
        self,
        agent: AgentProfile,
        opportunities: Iterable[AssetOpportunity],
        snapshot: MarketSnapshot,
        limit: int = 8,
    ) -> list[OpportunityEvaluation]:
        evaluations = [self.evaluate(agent, opportunity, snapshot) for opportunity in opportunities]
        evaluations.sort(
            key=lambda item: (
                item.conviction_score,
                item.strategy_fit_score,
                item.market_fit_score,
                item.opportunity.opportunity_score or Decimal("0.0000"),
            ),
            reverse=True,
        )
        return evaluations[:limit]

    def evaluate(
        self,
        agent: AgentProfile,
        opportunity: AssetOpportunity,
        snapshot: MarketSnapshot,
    ) -> OpportunityEvaluation:
        yield_score = self._normalize_percent(opportunity.projected_yield, Decimal("0.1200"))
        appreciation_score = self._normalize_percent(opportunity.projected_appreciation, Decimal("0.1500"))
        liquidity_score = opportunity.liquidity_score or Decimal("0.5000")
        risk_score = opportunity.risk_score or Decimal("0.5000")
        strategy_fit = self._strategy_fit(agent, opportunity)
        market_fit = self._market_fit(opportunity, snapshot)
        risk_alignment = self._clamp(agent.risk_tolerance - (risk_score * Decimal("0.55")) + Decimal("0.3500"))

        conviction = self._clamp(
            (yield_score * Decimal("0.18"))
            + (appreciation_score * Decimal("0.22"))
            + (liquidity_score * Decimal("0.12"))
            + (strategy_fit * Decimal("0.20"))
            + (market_fit * Decimal("0.16"))
            + (risk_alignment * Decimal("0.12"))
        )
        expected_upside = ((opportunity.projected_yield or Decimal("0.0000")) + (
            opportunity.projected_appreciation or Decimal("0.0000")
        ) - (risk_score * Decimal("0.0250"))).quantize(Decimal("0.0001"))
        action = self._select_action(agent, opportunity, conviction, risk_score, market_fit)
        capital_required = self._capital_required(action, opportunity.asking_price)

        factor_weights = {
            "yield": float(yield_score),
            "appreciation": float(appreciation_score),
            "liquidity": float(liquidity_score),
            "risk_alignment": float(risk_alignment),
            "strategy_fit": float(strategy_fit),
            "market_fit": float(market_fit),
        }
        rationale = self._rationale(agent, opportunity, action, conviction, risk_score, market_fit)

        return OpportunityEvaluation(
            opportunity=opportunity,
            action=action,
            conviction_score=conviction.quantize(Decimal("0.0001")),
            risk_score=risk_score.quantize(Decimal("0.0001")),
            expected_upside=expected_upside,
            strategy_fit_score=strategy_fit.quantize(Decimal("0.0001")),
            market_fit_score=market_fit.quantize(Decimal("0.0001")),
            capital_required=capital_required.quantize(Decimal("0.01")),
            factor_weights=factor_weights,
            rationale_summary=rationale,
        )

    def _strategy_fit(self, agent: AgentProfile, opportunity: AssetOpportunity) -> Decimal:
        base = Decimal("0.4200")
        if opportunity.asset_type.value in set(agent.target_asset_types):
            base += Decimal("0.3000")

        strategy_bonus = {
            "income": {"rental", "residential"},
            "growth": {"land", "mixed_use"},
            "development": {"land", "mixed_use", "commercial"},
            "opportunistic": {"land", "commercial", "mixed_use"},
            "core_plus": {"residential", "commercial", "industrial"},
            "value": {"residential", "commercial"},
        }
        if opportunity.asset_type.value in strategy_bonus.get(agent.strategy_type.value, set()):
            base += Decimal("0.1800")
        return self._clamp(base)

    def _market_fit(self, opportunity: AssetOpportunity, snapshot: MarketSnapshot) -> Decimal:
        demand_key = f"{opportunity.asset_type.value}_demand"
        supply_key = f"{opportunity.asset_type.value}_supply"
        snapshot_demand = Decimal(str(snapshot.demand_signals.get(demand_key, snapshot.demand_signals.get("residential_demand", 0.5))))
        snapshot_supply = Decimal(str(snapshot.supply_signals.get(supply_key, snapshot.supply_signals.get("residential_supply", 0.5))))
        opportunity_demand = Decimal(str(opportunity.opportunity_factors.get("demand_depth", snapshot_demand)))
        opportunity_supply_tension = Decimal(str(opportunity.opportunity_factors.get("supply_tension", Decimal("1.0") - snapshot_supply)))
        demand = (snapshot_demand * Decimal("0.58")) + (opportunity_demand * Decimal("0.42"))
        supply_tension = ((Decimal("1.0") - snapshot_supply) * Decimal("0.55")) + (opportunity_supply_tension * Decimal("0.45"))
        capital_availability = Decimal(str(snapshot.macro_indicators.get("capital_availability", 0.5)))
        rate_pressure = Decimal(str(snapshot.macro_indicators.get("interest_rate_pressure", 0.5)))
        return self._clamp((demand * Decimal("0.38")) + (supply_tension * Decimal("0.24")) + (capital_availability * Decimal("0.22")) + ((Decimal("1.0") - rate_pressure) * Decimal("0.16")))

    def _select_action(
        self,
        agent: AgentProfile,
        opportunity: AssetOpportunity,
        conviction: Decimal,
        risk_score: Decimal,
        market_fit: Decimal,
    ) -> DecisionAction:
        if conviction < Decimal("0.5200"):
            return DecisionAction.INVESTIGATE
        if risk_score > agent.risk_tolerance + Decimal("0.1400"):
            return DecisionAction.INVESTIGATE
        if opportunity.asset_type.value == "land":
            return DecisionAction.BUY if conviction >= Decimal("0.7000") else DecisionAction.INVESTIGATE
        if opportunity.asset_type.value in {"commercial", "mixed_use"} and market_fit >= Decimal("0.6200"):
            return DecisionAction.RENOVATE if conviction >= Decimal("0.7600") else DecisionAction.BUY
        if opportunity.asset_type.value in {"residential", "rental"}:
            return DecisionAction.LEASE if agent.strategy_type.value == "income" else DecisionAction.BUY
        return DecisionAction.HOLD

    def _capital_required(self, action: DecisionAction, asking_price: Decimal) -> Decimal:
        if action == DecisionAction.BUY:
            return asking_price * Decimal("0.18")
        if action == DecisionAction.LEASE:
            return asking_price * Decimal("0.06")
        if action == DecisionAction.RENOVATE:
            return asking_price * Decimal("0.10")
        return Decimal("0.00")

    def _rationale(
        self,
        agent: AgentProfile,
        opportunity: AssetOpportunity,
        action: DecisionAction,
        conviction: Decimal,
        risk_score: Decimal,
        market_fit: Decimal,
    ) -> str:
        return (
            f"{agent.name} selects {action.value} for {opportunity.title}: "
            f"strategy fit is strong for a {agent.strategy_type.value} mandate, "
            f"market fit is {market_fit:.2f}, risk is {risk_score:.2f}, "
            f"and conviction is {conviction:.2f}."
        )

    def _normalize_percent(self, value: Decimal | None, ceiling: Decimal) -> Decimal:
        if value is None:
            return Decimal("0.4000")
        return self._clamp(value / ceiling)

    def _clamp(self, value: Decimal) -> Decimal:
        return min(Decimal("1.0000"), max(Decimal("0.0000"), value))


class GuardrailService:
    def evaluate(
        self,
        city: CityModel,
        agent: AgentProfile,
        evaluation: OpportunityEvaluation,
        snapshot: MarketSnapshot,
        now: datetime | None = None,
    ) -> GuardrailResult:
        current_time = now or datetime.now(timezone.utc)
        portfolio = agent.portfolio
        available_capital = (portfolio.cash_balance if portfolio else agent.current_capital) * agent.leverage_limit
        concentration_limit = (portfolio.current_value if portfolio else agent.current_capital) * Decimal("0.3500")
        data_age_seconds = (current_time - snapshot.data_freshness_at).total_seconds()

        checks = (
            GuardrailCheck(
                name="asset_type_allowed",
                passed=evaluation.opportunity.asset_type.value in city.property_types,
                severity="hard",
                message="Asset type is not enabled for this city model",
            ),
            GuardrailCheck(
                name="target_fit",
                passed=evaluation.opportunity.asset_type.value in agent.target_asset_types,
                severity="soft",
                message="Asset is outside this persona's target mandate",
            ),
            GuardrailCheck(
                name="budget",
                passed=evaluation.capital_required <= available_capital,
                severity="hard",
                message="Capital required exceeds available cash plus leverage",
            ),
            GuardrailCheck(
                name="concentration",
                passed=evaluation.capital_required <= concentration_limit or evaluation.capital_required == Decimal("0.00"),
                severity="hard",
                message="Position would exceed concentration limit",
            ),
            GuardrailCheck(
                name="risk_threshold",
                passed=evaluation.risk_score <= agent.risk_tolerance + Decimal("0.1800"),
                severity="hard",
                message="Risk exceeds persona threshold",
            ),
            GuardrailCheck(
                name="confidence",
                passed=evaluation.conviction_score >= Decimal("0.5400") or evaluation.action == DecisionAction.INVESTIGATE,
                severity="soft",
                message="Conviction is below execution threshold",
            ),
            GuardrailCheck(
                name="data_freshness",
                passed=data_age_seconds <= 36 * 60 * 60,
                severity="hard",
                message="Market snapshot is stale",
            ),
        )
        allowed = all(check.passed for check in checks if check.severity == "hard")
        return GuardrailResult(allowed=allowed, checks=checks)


class ConflictResolutionService:
    def resolve(self, candidates: Iterable[DecisionCandidate]) -> ConflictResolution:
        winners: set[str] = set()
        losers: dict[str, str] = {}
        grouped: dict[str, list[DecisionCandidate]] = {}

        for candidate in candidates:
            if not candidate.guardrails.allowed or candidate.evaluation.action not in ACQUISITION_ACTIONS:
                winners.add(candidate.agent.id.hex)
                continue
            grouped.setdefault(candidate.evaluation.opportunity.id.hex, []).append(candidate)

        for opportunity_id, group in grouped.items():
            ranked = sorted(
                group,
                key=lambda candidate: (
                    candidate.evaluation.conviction_score,
                    candidate.evaluation.strategy_fit_score,
                    candidate.agent.current_capital,
                ),
                reverse=True,
            )
            winner = ranked[0]
            winners.add(winner.agent.id.hex)
            for loser in ranked[1:]:
                losers[loser.agent.id.hex] = (
                    f"Lost competitive allocation for opportunity {opportunity_id} to a higher-conviction agent"
                )

        return ConflictResolution(winners=frozenset(winners), losers=losers)
