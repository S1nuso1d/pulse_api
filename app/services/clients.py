from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Client
from app.utils.phone import normalize_phone


def get_client(db: Session, client_id: int) -> Client | None:
    return db.get(Client, client_id)


def find_clients(db: Session, phone: str | None, limit: int, offset: int) -> list[Client]:
    statement = select(Client)
    if phone is not None:
        statement = statement.where(Client.phone == normalize_phone(phone))
    return list(db.scalars(statement.order_by(Client.id).limit(limit).offset(offset)).all())
