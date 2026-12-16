from datetime import date

from sqlalchemy import CheckConstraint, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.plan import Plan


class Membership(Base):
    __tablename__ = "memberships"
    __table_args__ = (
        CheckConstraint(
            "remaining_visits IS NULL OR remaining_visits >= 0",
            name="ck_remaining_non_negative",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"), index=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("plans.id"))
    purchased_on: Mapped[date]
    expires_on: Mapped[date]
    total_visits: Mapped[int | None]
    remaining_visits: Mapped[int | None]

    plan: Mapped[Plan] = relationship()
