from sqlalchemy.orm import Session

from app.models import Plan

DEFAULT_PLANS = [
    {"id": 1, "name": "Разовое", "visits_count": 1, "duration_days": 7, "price": 1000},
    {"id": 2, "name": "8 занятий", "visits_count": 8, "duration_days": 30, "price": 6000},
    {"id": 3, "name": "Безлимит", "visits_count": None, "duration_days": 30, "price": 9000},
]


def seed_plans(db: Session) -> None:
    """Создаёт стартовые тарифы, не перезаписывая существующие."""
    for item in DEFAULT_PLANS:
        if db.get(Plan, item["id"]) is None:
            db.add(Plan(**item))
    db.commit()
