from sqlalchemy import desc, select
from sqlalchemy.orm import Session, joinedload

from app.db.models import CityModel, DecisionResult


class DecisionRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def recent_for_city(self, city: CityModel, limit: int = 50) -> list[DecisionResult]:
        stmt = (
            select(DecisionResult)
            .where(DecisionResult.city_id == city.id)
            .options(joinedload(DecisionResult.agent), joinedload(DecisionResult.opportunity))
            .order_by(desc(DecisionResult.created_at))
            .limit(limit)
        )
        return list(self.session.scalars(stmt).unique())
