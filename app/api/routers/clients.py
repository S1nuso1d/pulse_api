from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.models import Client
from app.schemas import ClientCreate, ClientDetail, ClientOut
from app.services import get_active_membership
from app.services.clients import find_clients

router = APIRouter(tags=["Клиенты"])
PHONE_EXISTS = "Клиент с таким телефоном уже существует"
CLIENT_NOT_FOUND = "Клиент не найден"


@router.post(
    "/clients",
    response_model=ClientOut,
    status_code=status.HTTP_201_CREATED,
    summary="Зарегистрировать клиента",
)
def create_client(payload: ClientCreate, db: Session = Depends(get_db)):
    if db.scalar(select(Client.id).where(Client.phone == payload.phone)) is not None:
        raise HTTPException(status_code=409, detail=PHONE_EXISTS)
    client = Client(name=payload.name, phone=payload.phone)
    db.add(client)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail=PHONE_EXISTS) from None
    db.refresh(client)
    return client


@router.get(
    "/clients", response_model=list[ClientOut], summary="Список клиентов / поиск по телефону"
)
def search_clients(
    phone: str | None = Query(
        default=None, max_length=32, description="Телефон в любом поддерживаемом формате"
    ),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    try:
        return find_clients(db, phone, limit, offset)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get(
    "/clients/{client_id}", response_model=ClientDetail, summary="Клиент и его активный абонемент"
)
def get_client_detail(client_id: int, db: Session = Depends(get_db)):
    client = db.get(Client, client_id)
    if client is None:
        raise HTTPException(status_code=404, detail=CLIENT_NOT_FOUND)
    return {
        "id": client.id,
        "name": client.name,
        "phone": client.phone,
        "active_membership": get_active_membership(db, client_id),
    }
