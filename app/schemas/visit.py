from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field, field_serializer

from .common import ORMModel


class _UTCDatetimeModel(ORMModel):
    @field_serializer("visited_at", check_fields=False)
    def serialize_visited_at(self, value: datetime) -> datetime:
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


class VisitOut(_UTCDatetimeModel):
    id: int
    client_id: int
    membership_id: int
    visited_at: datetime


class VisitCreated(BaseModel):
    visit: VisitOut
    remaining_visits: Optional[int] = Field(
        description="Остаток занятий после списания; null — безлимит"
    )


class VisitHistoryItem(_UTCDatetimeModel):
    id: int
    membership_id: int
    visited_at: datetime
