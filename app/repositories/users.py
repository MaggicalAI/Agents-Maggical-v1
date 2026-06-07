from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import WaitlistUser


class WaitlistRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_email(self, email: str) -> WaitlistUser | None:
        stmt = select(WaitlistUser).where(WaitlistUser.email == email.lower())
        return self.session.scalar(stmt)

    def create(self, user: WaitlistUser) -> WaitlistUser:
        self.session.add(user)
        self.session.commit()
        self.session.refresh(user)
        return user
