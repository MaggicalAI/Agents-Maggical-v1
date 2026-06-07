from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.db.models import CityCode
from app.db.session import get_db
from app.repositories.cities import CityRepository
from app.schemas.simulation import SimulationTickRequest, SimulationTickResponse
from app.services.seed import seed_reference_data
from app.services.simulation import SimulationService

router = APIRouter(prefix="/simulation")


@router.post("/seed", dependencies=[Depends(require_admin)])
def seed_simulation_data(session: Session = Depends(get_db)) -> dict[str, str]:
    seed_reference_data(session)
    return {"status": "seeded"}


@router.post("/tick", response_model=list[SimulationTickResponse], dependencies=[Depends(require_admin)])
def run_simulation_tick(
    payload: SimulationTickRequest,
    session: Session = Depends(get_db),
) -> list[SimulationTickResponse]:
    service = SimulationService(session)
    city_repo = CityRepository(session)
    cities = city_repo.list_cities()

    if not cities:
        seed_reference_data(session)
        cities = city_repo.list_cities()

    if payload.city_id:
        try:
            city_code = CityCode(payload.city_id)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=f"Unknown city '{payload.city_id}'") from exc

        city = city_repo.get_by_code(city_code)
        if city is None:
            return []
        runs = [service.tick_city(city, payload.cycle_date)]
    else:
        runs = [service.tick_city(city, payload.cycle_date) for city in cities]

    return [
        SimulationTickResponse(
            simulation_run_id=str(run.id),
            city_id=run.city.code.value,
            cycle_date=run.cycle_date,
            status=run.status.value,
            metrics_snapshot=run.metrics_snapshot,
        )
        for run in runs
    ]
