from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.core import clock
from app.db import Base, get_db, make_engine
from app.main import app
from app.services import seed_plans


@pytest.fixture()
def session_factory():
    """Чистая in-memory SQLite с тарифами. Боевая pulsea.db не затрагивается."""
    engine = make_engine("sqlite://")
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False)
    with factory() as db:
        seed_plans(db)
    yield factory
    engine.dispose()


@pytest.fixture()
def client(session_factory):
    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    # TestClient без `with` не запускает lifespan: боевая БД не создаётся.
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture()
def set_today(monkeypatch):
    """Подменяет «сегодня» в часовом поясе клуба: set_today(date(2026, 1, 1))."""

    def _set(value: date) -> None:
        monkeypatch.setattr(clock, "today", lambda: value)

    return _set
