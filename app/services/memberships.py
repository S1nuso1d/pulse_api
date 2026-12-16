import threading
from datetime import date, timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.exceptions import ActiveMembershipExists
from app.models import Membership, Plan


def get_active_membership(
    db: Session, client_id: int, today: date | None = None
) -> Membership | None:
    today = today or clock.today()
    statement = (
        select(Membership)
        .where(
            Membership.client_id == client_id,
            Membership.purchased_on <= today,
            Membership.expires_on >= today,
            or_(Membership.remaining_visits.is_(None), Membership.remaining_visits > 0),
        )
        .order_by(Membership.purchased_on.desc(), Membership.id.desc())
        .limit(1)
    )
    return db.scalars(statement).first()


# Защищает check-then-insert в пределах одного процесса. См. README об ограничении.
_sale_lock = threading.Lock()


def sell_membership(db: Session, client_id: int, plan: Plan) -> Membership:
    with _sale_lock:
        purchase_date = clock.today()
        if get_active_membership(db, client_id, purchase_date) is not None:
            raise ActiveMembershipExists
        membership = Membership(
            client_id=client_id,
            plan_id=plan.id,
            purchased_on=purchase_date,
            expires_on=purchase_date + timedelta(days=plan.duration_days),
            total_visits=plan.visits_count,
            remaining_visits=plan.visits_count,
        )
        db.add(membership)
        db.commit()
    db.refresh(membership)
    return membership
