from datetime import date
from typing import Optional

from pydantic import BaseModel, Field

from .common import ORMModel


class MembershipOut(ORMModel):
    id: int
    client_id: int
    plan_id: int
    purchased_on: date
    expires_on: date = Field(description="Последний день действия (включительно)")
    total_visits: Optional[int]
    remaining_visits: Optional[int] = Field(description="Остаток занятий; null — безлимит")


class MembershipCreate(BaseModel):
    plan_id: int = Field(gt=0, examples=[2])
