from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core import clock
from app.core.exceptions import NoActiveMembership
from app.models import Membership, Visit
from .memberships import get_active_membership


def register_visit(db: Session, client_id: int) -> tuple[Visit, int | None]:
    """Записывает визит и атомарно списывает одно занятие, если тариф лимитный."""
    membership = get_active_membership(db, client_id)
    if membership is None:
        raise NoActiveMembership

    if membership.remaining_visits is not None:
        result = db.execute(
            update(Membership)
            .where(Membership.id == membership.id, Membership.remaining_visits > 0)
            .values(remaining_visits=Membership.remaining_visits - 1)
        )
        if result.rowcount == 0:
            db.rollback()
            raise NoActiveMembership

    visit = Visit(client_id=client_id, membership_id=membership.id, visited_at=clock.utcnow())
    db.add(visit)
    db.commit()
    db.refresh(visit)
    db.refresh(membership)
    return visit, membership.remaining_visits


def get_visit_history(db: Session, client_id: int) -> list[Visit]:
    statement = (
        select(Visit)
        .where(Visit.client_id == client_id)
        .order_by(Visit.visited_at.desc(), Visit.id.desc())
    )
    return list(db.scalars(statement).all())
