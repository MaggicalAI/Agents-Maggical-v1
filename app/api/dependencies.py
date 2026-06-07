from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models import CityCode, CityModel
from app.db.session import get_db
from app.repositories.cities import CityRepository

def get_city_by_id(city_id: str, session: Session = Depends(get_db)) -> CityModel:
    try:
        city_code = CityCode(city_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=f"Unknown city '{city_id}'") from exc

    city = CityRepository(session).get_by_code(city_code)
    if city is None:
        raise HTTPException(status_code=404, detail=f"City '{city_id}' not found in database")
    return city


def require_admin(x_admin_api_key: str | None = Header(default=None)) -> None:
    if not settings.admin_api_key:
        return
    if x_admin_api_key != settings.admin_api_key:
        raise HTTPException(status_code=401, detail="Invalid admin API key")
