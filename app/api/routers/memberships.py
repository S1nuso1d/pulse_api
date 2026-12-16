from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.exceptions import ActiveMembershipExists
from app.models import Client, Plan
from app.schemas import MembershipCreate, MembershipOut
from app.services import sell_membership
from .clients import CLIENT_NOT_FOUND

router = APIRouter(tags=["Абонементы"])


@router.post(
    "/clients/{client_id}/memberships",
    response_model=MembershipOut,
    status_code=status.HTTP_201_CREATED,
    summary="Продать абонемент",
)
def create_membership(client_id: int, payload: MembershipCreate, db: Session = Depends(get_db)):
    if db.get(Client, client_id) is None:
        raise HTTPException(status_code=404, detail=CLIENT_NOT_FOUND)
    plan = db.get(Plan, payload.plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Тариф не найден")
    try:
        return sell_membership(db, client_id, plan)
    except ActiveMembershipExists:
        raise HTTPException(
            status_code=409, detail="У клиента уже есть активный абонемент"
        ) from None
