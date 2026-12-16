"""Тесты бизнес-логики и защиты от гонок (на файловой SQLite с несколькими потоками)."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.db import Base, make_engine
from app.models import Client, Membership, Plan, Visit
from app.services import (
    ActiveMembershipExists,
    NoActiveMembership,
    get_active_membership,
    register_visit,
    seed_plans,
    sell_membership,
)


@pytest.fixture()
def file_session_factory(tmp_path):
    engine = make_engine(f"sqlite:///{tmp_path / 'race.db'}")
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False)
    with factory() as db:
        seed_plans(db)
        db.add(Client(name="Иван", phone="+79990000001"))
        db.commit()
    yield factory
    engine.dispose()


def test_seed_plans_is_idempotent_and_does_not_overwrite(session_factory):
    with session_factory() as db:
        db.get(Plan, 2).price = 7777
        db.commit()
        seed_plans(db)
        seed_plans(db)
        assert db.scalar(select(func.count()).select_from(Plan)) == 3
        assert db.get(Plan, 2).price == 7777


def test_membership_boundaries(session_factory):
    with session_factory() as db:
        db.add(Client(name="Иван", phone="+79990000001"))
        db.commit()
        plan = db.get(Plan, 2)
        db.add(
            Membership(
                client_id=1,
                plan_id=2,
                purchased_on=date(2026, 1, 1),
                expires_on=date(2026, 1, 31),
                total_visits=8,
                remaining_visits=8,
            )
        )
        db.commit()
        assert get_active_membership(db, 1, date(2025, 12, 31)) is None  # ещё не куплен
        assert get_active_membership(db, 1, date(2026, 1, 1)) is not None
        assert (
            get_active_membership(db, 1, date(2026, 1, 31)) is not None
        )  # последний день включительно
        assert get_active_membership(db, 1, date(2026, 2, 1)) is None
        assert plan.duration_days == 30


def test_database_rejects_negative_remaining_visits(session_factory):
    with session_factory() as db:
        db.add(Client(name="Иван", phone="+79990000001"))
        db.commit()
        db.add(
            Membership(
                client_id=1,
                plan_id=1,
                purchased_on=date.today(),
                expires_on=date.today() + timedelta(days=7),
                total_visits=1,
                remaining_visits=-1,
            )
        )
        with pytest.raises(IntegrityError):
            db.commit()


def test_foreign_keys_are_enforced(session_factory):
    with session_factory() as db:
        db.add(Visit(client_id=999, membership_id=999, visited_at=date.today()))
        with pytest.raises(IntegrityError):
            db.commit()


def test_concurrent_sales_create_exactly_one_membership(file_session_factory):
    def attempt(_):
        with file_session_factory() as db:
            try:
                sell_membership(db, 1, db.get(Plan, 2))
                return "sold"
            except ActiveMembershipExists:
                return "conflict"

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(attempt, range(8)))

    assert results.count("sold") == 1
    assert results.count("conflict") == 7
    with file_session_factory() as db:
        assert db.scalar(select(func.count()).select_from(Membership)) == 1


def test_concurrent_visits_never_overspend_the_last_session(file_session_factory):
    with file_session_factory() as db:
        sell_membership(db, 1, db.get(Plan, 1))  # одно занятие

    def attempt(_):
        with file_session_factory() as db:
            try:
                register_visit(db, 1)
                return "visit"
            except NoActiveMembership:
                return "refused"

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(attempt, range(8)))

    assert results.count("visit") == 1
    with file_session_factory() as db:
        assert db.scalar(select(func.count()).select_from(Visit)) == 1
        assert db.scalars(select(Membership.remaining_visits)).one() == 0
