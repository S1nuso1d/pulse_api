from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.models import Plan
from app.schemas import PlanOut

router = APIRouter(tags=["Тарифы"])


@router.get("/plans", response_model=list[PlanOut], summary="Список тарифов")
def list_plans(db: Session = Depends(get_db)):
    return db.scalars(select(Plan).order_by(Plan.id)).all()
