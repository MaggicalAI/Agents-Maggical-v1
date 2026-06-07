from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db.models import AgentProfile, AssetOpportunity, CityCode, CityModel, DecisionResult, MarketSnapshot, PortfolioState


class CityRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list_cities(self) -> list[CityModel]:
        stmt = (
            select(CityModel)
            .where(CityModel.is_active.is_(True))
            .options(
                selectinload(CityModel.neighborhoods),
                selectinload(CityModel.asset_rules),
                selectinload(CityModel.macro_scenarios),
            )
            .order_by(CityModel.name)
        )
        return list(self.session.scalars(stmt))

    def get_by_code(self, city_code: CityCode) -> CityModel | None:
        stmt = (
            select(CityModel)
            .where(CityModel.code == city_code)
            .options(
                selectinload(CityModel.neighborhoods),
                selectinload(CityModel.asset_rules),
                selectinload(CityModel.macro_scenarios),
            )
        )
        return self.session.scalar(stmt)

    def get_detail(self, city_id) -> CityModel | None:
        return self.session.get(CityModel, city_id)

    def get_summary(self, city_id) -> dict[str, object]:
        city = self.session.get(CityModel, city_id)
        if city is None:
            return {}

        totals_stmt = (
            select(
                func.count(AgentProfile.id),
                func.coalesce(func.sum(PortfolioState.cash_balance), 0),
                func.coalesce(func.sum(PortfolioState.deployed_capital), 0),
                func.coalesce(func.sum(PortfolioState.current_value), 0),
                func.coalesce(func.avg(PortfolioState.performance_score), 0),
                func.coalesce(func.avg(PortfolioState.decision_quality_score), 0),
            )
            .join(PortfolioState, PortfolioState.agent_id == AgentProfile.id, isouter=True)
            .where(AgentProfile.city_id == city_id, AgentProfile.is_active.is_(True))
        )
        agent_count, cash_balance, deployed_capital, current_value, perf_score, decision_quality = self.session.execute(
            totals_stmt
        ).one()

        latest_market_stmt = (
            select(MarketSnapshot)
            .where(MarketSnapshot.city_id == city_id)
            .order_by(MarketSnapshot.snapshot_date.desc(), MarketSnapshot.created_at.desc())
            .limit(1)
        )
        latest_market = self.session.scalar(latest_market_stmt)

        open_opportunities_stmt = (
            select(func.count(AssetOpportunity.id))
            .where(AssetOpportunity.city_id == city_id, AssetOpportunity.is_active.is_(True))
        )
        open_opportunities = self.session.scalar(open_opportunities_stmt) or 0

        recent_decisions_stmt = (
            select(func.count(DecisionResult.id))
            .where(DecisionResult.city_id == city_id)
        )
        decisions_count = self.session.scalar(recent_decisions_stmt) or 0

        total_capital = cash_balance + deployed_capital

        return {
            "id": city.code.value,
            "name": city.name,
            "country": city.country,
            "currency": city.currency.value,
            "timezone": city.timezone,
            "agent_count": int(agent_count or 0),
            "total_capital": total_capital,
            "cash_available": cash_balance,
            "deployed_capital": deployed_capital,
            "portfolio_value": current_value,
            "market_performance_score": perf_score,
            "decision_quality_score": decision_quality,
            "open_opportunities": int(open_opportunities),
            "decisions_count": int(decisions_count),
            "macro_snapshot": latest_market.macro_indicators if latest_market else {},
            "market_snapshot_date": latest_market.snapshot_date if latest_market else None,
        }
