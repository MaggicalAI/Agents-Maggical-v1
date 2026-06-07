from sqlalchemy import desc, select
from sqlalchemy.orm import Session, joinedload

from app.db.models import AgentProfile, CityModel, PortfolioState


class AgentRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list_leaderboard(self, city: CityModel, limit: int = 20) -> list[tuple[AgentProfile, PortfolioState | None]]:
        stmt = (
            select(AgentProfile, PortfolioState)
            .join(PortfolioState, PortfolioState.agent_id == AgentProfile.id, isouter=True)
            .where(AgentProfile.city_id == city.id, AgentProfile.is_active.is_(True))
            .order_by(
                desc(PortfolioState.performance_score),
                desc(PortfolioState.current_value),
                AgentProfile.name,
            )
            .limit(limit)
        )
        return list(self.session.execute(stmt).all())

    def list_for_city(self, city: CityModel) -> list[AgentProfile]:
        stmt = (
            select(AgentProfile)
            .where(AgentProfile.city_id == city.id, AgentProfile.is_active.is_(True))
            .options(joinedload(AgentProfile.portfolio))
            .order_by(AgentProfile.external_id)
        )
        return list(self.session.scalars(stmt).unique())
