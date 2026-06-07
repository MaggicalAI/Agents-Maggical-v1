from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.models import WaitlistUser
from app.db.session import get_db
from app.repositories.users import WaitlistRepository
from app.schemas.simulation import WaitlistCreateRequest, WaitlistResponse

router = APIRouter(prefix="/users")


@router.post("/waitlist", response_model=WaitlistResponse)
def create_waitlist_user(
    payload: WaitlistCreateRequest,
    session: Session = Depends(get_db),
) -> WaitlistResponse:
    repository = WaitlistRepository(session)
    existing = repository.get_by_email(str(payload.email))
    if existing is not None:
        return WaitlistResponse(
            id=str(existing.id),
            email=existing.email,
            user_type=existing.user_type.value,
            use_case_interest=existing.use_case_interest,
            firm_name=existing.firm_name,
            geography_interest=existing.geography_interest,
            ticket_size=existing.ticket_size,
            notes=existing.notes,
            created_at=existing.created_at,
        )

    waitlist_user = WaitlistUser(
        email=str(payload.email).lower(),
        user_type=payload.user_type,
        use_case_interest=payload.use_case_interest,
        firm_name=payload.firm_name,
        geography_interest=payload.geography_interest,
        ticket_size=payload.ticket_size,
        notes=payload.notes,
    )
    saved = repository.create(waitlist_user)
    return WaitlistResponse(
        id=str(saved.id),
        email=saved.email,
        user_type=saved.user_type.value,
        use_case_interest=saved.use_case_interest,
        firm_name=saved.firm_name,
        geography_interest=saved.geography_interest,
        ticket_size=saved.ticket_size,
        notes=saved.notes,
        created_at=saved.created_at,
    )
