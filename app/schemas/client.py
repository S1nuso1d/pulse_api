from pydantic import BaseModel, Field, field_validator

from app.utils.phone import normalize_phone
from .common import ORMModel
from .membership import MembershipOut


class ClientCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150, examples=["Иван Иванов"])
    phone: str = Field(max_length=32, examples=["+7 (999) 000-00-01"])

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Имя не должно быть пустым")
        return value

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        return normalize_phone(value)


class ClientOut(ORMModel):
    id: int
    name: str
    phone: str


class ClientDetail(ClientOut):
    active_membership: MembershipOut | None
