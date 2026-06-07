from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.db.models import AssetOpportunity, CityModel


class OpportunityRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def top_for_city(self, city: CityModel, limit: int = 20) -> list[AssetOpportunity]:
        stmt = (
            select(AssetOpportunity)
            .where(AssetOpportunity.city_id == city.id, AssetOpportunity.is_active.is_(True))
            .order_by(
                desc(AssetOpportunity.opportunity_score),
                desc(AssetOpportunity.projected_appreciation),
                AssetOpportunity.title,
            )
            .limit(limit)
        )
        return list(self.session.scalars(stmt))
