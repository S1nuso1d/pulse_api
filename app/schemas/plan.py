from typing import Optional

from pydantic import Field

from .common import ORMModel


class PlanOut(ORMModel):
    id: int
    name: str
    visits_count: Optional[int] = Field(description="Число занятий; null — безлимит")
    duration_days: int
    price: int = Field(description="Цена в рублях")
