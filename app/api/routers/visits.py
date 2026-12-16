from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.exceptions import NoActiveMembership
from app.models import Client
from app.schemas import VisitCreated, VisitHistoryItem
from app.services import get_visit_history, register_visit
from .clients import CLIENT_NOT_FOUND

router = APIRouter(tags=["Посещения"])


@router.post(
    "/clients/{client_id}/visits",
    response_model=VisitCreated,
    status_code=status.HTTP_201_CREATED,
    summary="Отметить посещение",
)
def create_visit(client_id: int, db: Session = Depends(get_db)):
    if db.get(Client, client_id) is None:
        raise HTTPException(status_code=404, detail=CLIENT_NOT_FOUND)
    try:
        visit, remaining = register_visit(db, client_id)
    except NoActiveMembership:
        raise HTTPException(status_code=400, detail="Нет активного абонемента") from None
    return {"visit": visit, "remaining_visits": remaining}


@router.get(
    "/clients/{client_id}/visits",
    response_model=list[VisitHistoryItem],
    summary="История посещений (новые сверху)",
)
def get_client_visit_history(client_id: int, db: Session = Depends(get_db)):
    if db.get(Client, client_id) is None:
        raise HTTPException(status_code=404, detail=CLIENT_NOT_FOUND)
    return get_visit_history(db, client_id)
