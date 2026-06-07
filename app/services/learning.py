from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from app.db.models import (
    AgentLearningSignal,
    AgentMemory,
    AgentProfile,
    AssetOpportunity,
    DecisionResult,
    DecisionStatus,
    LearningSignalType,
    MemoryType,
)


class LearningSignalService:
    def build_memory(
        self,
        agent: AgentProfile,
        opportunity: AssetOpportunity,
        decision: DecisionResult,
    ) -> AgentMemory:
        outcome_summary = self._outcome_summary(decision)
        return AgentMemory(
            agent_id=agent.id,
            decision_id=decision.id,
            memory_type=MemoryType.THESIS,
            thesis=decision.rationale_summary,
            outcome_summary=outcome_summary,
            confidence_at_decision=decision.conviction_score,
            expected_return=decision.expected_upside,
            realized_return=None,
            tags=[decision.action.value, opportunity.asset_type.value, agent.strategy_type.value],
            memory_payload={
                "opportunity_id": str(opportunity.id),
                "opportunity_score": float(opportunity.opportunity_score or 0),
                "guardrails": decision.guardrail_report,
                "factor_weights": decision.factor_weights,
            },
        )

    def build_signal(
        self,
        agent: AgentProfile,
        memory: AgentMemory,
        decision: DecisionResult,
    ) -> AgentLearningSignal:
        signal_type = self._signal_type(decision)
        score = self._signal_score(decision)
        return AgentLearningSignal(
            agent_id=agent.id,
            memory_id=memory.id,
            signal_type=signal_type,
            score=score,
            source="simulation_decision_engine",
            feature_vector={
                "conviction_score": float(decision.conviction_score),
                "risk_score": float(decision.risk_score or 0),
                "expected_upside": float(decision.expected_upside or 0),
                "status": decision.status.value,
                "action": decision.action.value,
            },
            notes=self._learning_note(decision),
            applied_at=datetime.now(timezone.utc),
        )

    def _outcome_summary(self, decision: DecisionResult) -> str:
        if decision.status == DecisionStatus.EXECUTED:
            return "Action passed guardrails and won allocation; monitor expected versus realized return."
        if decision.status == DecisionStatus.BLOCKED:
            return f"Action blocked before execution: {decision.blocked_reason}"
        if decision.status == DecisionStatus.EXPIRED:
            return f"Action expired during market conflict: {decision.blocked_reason}"
        return "Action proposed for investigation and later outcome tracking."

    def _signal_type(self, decision: DecisionResult) -> LearningSignalType:
        if decision.status == DecisionStatus.BLOCKED:
            return LearningSignalType.RISK_DISCIPLINE
        if decision.status == DecisionStatus.EXPIRED:
            return LearningSignalType.CONVICTION_CALIBRATION
        if (decision.expected_upside or Decimal("0.0000")) >= Decimal("0.0800"):
            return LearningSignalType.THESIS_SCORE
        return LearningSignalType.MARKET_PATTERN

    def _signal_score(self, decision: DecisionResult) -> Decimal:
        base = decision.conviction_score * Decimal("100")
        if decision.status == DecisionStatus.EXECUTED:
            base += Decimal("8.0000")
        elif decision.status == DecisionStatus.BLOCKED:
            base -= Decimal("18.0000")
        elif decision.status == DecisionStatus.EXPIRED:
            base -= Decimal("6.0000")
        return min(Decimal("100.0000"), max(Decimal("0.0000"), base)).quantize(Decimal("0.0001"))

    def _learning_note(self, decision: DecisionResult) -> str:
        if decision.status == DecisionStatus.EXECUTED:
            return "Increase weight for similar thesis if future outcome confirms expected upside."
        if decision.status == DecisionStatus.BLOCKED:
            return "Lower execution appetite under similar risk and guardrail conditions."
        if decision.status == DecisionStatus.EXPIRED:
            return "Improve bid conviction or avoid crowded assets with weak differentiation."
        return "Track whether investigation-first routing improves loss avoidance."
