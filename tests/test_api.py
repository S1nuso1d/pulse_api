from datetime import date

import pytest

from tests.helpers import register, sell, visit


# ---------- тарифы ----------


def test_plans_match_spec(client):
    response = client.get("/plans")
    assert response.status_code == 200
    assert response.json() == [
        {"id": 1, "name": "Разовое", "visits_count": 1, "duration_days": 7, "price": 1000},
        {"id": 2, "name": "8 занятий", "visits_count": 8, "duration_days": 30, "price": 6000},
        {"id": 3, "name": "Безлимит", "visits_count": None, "duration_days": 30, "price": 9000},
    ]


# ---------- клиенты ----------


def test_register_client_returns_201_and_normalized_phone(client):
    created = register(client, phone="8 (999) 000-00-01", name="  Иван  ")
    assert created["phone"] == "+79990000001"
    assert created["name"] == "Иван"


def test_duplicate_phone_returns_409(client):
    register(client)
    response = client.post("/clients", json={"name": "Пётр", "phone": "79990000001"})
    assert response.status_code == 409


@pytest.mark.parametrize(
    "variant", ["+79990000001", "89990000001", "9990000001", "+7 (999) 000-00-01"]
)
def test_duplicate_phone_in_any_format_returns_409(client, variant):
    register(client, phone="79990000001")
    assert client.post("/clients", json={"name": "Пётр", "phone": variant}).status_code == 409


@pytest.mark.parametrize(
    "body",
    [
        {"name": "   ", "phone": "79990000001"},
        {"name": "", "phone": "79990000001"},
        {"name": "Иван", "phone": "abc"},
        {"name": "Иван", "phone": "123"},
        {"name": "Иван"},
        {"phone": "79990000001"},
        {"name": "И" * 151, "phone": "79990000001"},
    ],
)
def test_client_validation_returns_422(client, body):
    assert client.post("/clients", json=body).status_code == 422


def test_client_card_without_membership_has_null(client):
    customer = register(client)
    response = client.get(f"/clients/{customer['id']}")
    assert response.status_code == 200
    assert response.json()["active_membership"] is None


def test_client_card_shows_active_membership(client):
    customer = register(client)
    sell(client, customer["id"], 2)
    card = client.get(f"/clients/{customer['id']}").json()
    assert card["active_membership"]["plan_id"] == 2
    assert card["active_membership"]["remaining_visits"] == 8


def test_unknown_client_returns_404_everywhere(client):
    assert client.get("/clients/999").status_code == 404
    assert sell(client, 999, 1).status_code == 404
    assert visit(client, 999).status_code == 404
    assert client.get("/clients/999/visits").status_code == 404


def test_non_numeric_client_id_returns_422(client):
    assert client.get("/clients/abc").status_code == 422


# ---------- продажа абонементов ----------


def test_sell_membership_dates_follow_spec(client, set_today):
    """День покупки + N дней: «действует со дня покупки и ещё N дней»."""
    set_today(date(2026, 12, 15))
    customer = register(client)
    response = sell(client, customer["id"], 1)  # Разовое, 7 дней
    assert response.status_code == 201
    body = response.json()
    assert body["purchased_on"] == "2026-12-15"
    assert body["expires_on"] == "2026-12-22"
    assert body["total_visits"] == 1 and body["remaining_visits"] == 1


def test_unknown_plan_returns_404(client):
    customer = register(client)
    assert sell(client, customer["id"], 999).status_code == 404


@pytest.mark.parametrize("plan_id", [0, -1, "abc", None])
def test_invalid_plan_id_returns_422(client, plan_id):
    customer = register(client)
    assert sell(client, customer["id"], plan_id).status_code == 422


def test_second_active_membership_returns_409(client):
    customer = register(client)
    assert sell(client, customer["id"], 2).status_code == 201
    assert sell(client, customer["id"], 1).status_code == 409


def test_can_buy_again_after_visits_are_used_up(client):
    customer = register(client)
    sell(client, customer["id"], 1)
    assert visit(client, customer["id"]).status_code == 201
    assert sell(client, customer["id"], 2).status_code == 201


def test_can_buy_again_after_expiry(client, set_today):
    set_today(date(2026, 1, 1))
    customer = register(client)
    sell(client, customer["id"], 3)
    set_today(date(2026, 2, 1))  # абонемент действовал до 31 января включительно
    assert sell(client, customer["id"], 3).status_code == 201


# ---------- посещения ----------


def test_limited_membership_counts_down_then_returns_400(client):
    customer = register(client)
    cid = customer["id"]
    sell(client, cid, 2)  # 8 занятий

    remaining = [visit(client, cid).json()["remaining_visits"] for _ in range(8)]
    assert remaining == [7, 6, 5, 4, 3, 2, 1, 0]

    ninth = visit(client, cid)
    assert ninth.status_code == 400
    assert ninth.json()["detail"] == "Нет активного абонемента"
    assert client.get(f"/clients/{cid}").json()["active_membership"] is None


def test_unlimited_membership_does_not_decrease_visits(client):
    customer = register(client)
    cid = customer["id"]
    assert sell(client, cid, 3).json()["remaining_visits"] is None
    for _ in range(12):
        response = visit(client, cid)
        assert response.status_code == 201
        assert response.json()["remaining_visits"] is None
    assert len(client.get(f"/clients/{cid}/visits").json()) == 12


def test_visit_without_membership_returns_400(client):
    customer = register(client)
    response = visit(client, customer["id"])
    assert response.status_code == 400
    assert response.json()["detail"] == "Нет активного абонемента"


def test_visit_on_last_day_is_allowed_and_day_after_is_not(client, set_today):
    set_today(date(2026, 1, 1))
    customer = register(client)
    cid = customer["id"]
    assert sell(client, cid, 3).json()["expires_on"] == "2026-01-31"

    set_today(date(2026, 1, 31))
    assert visit(client, cid).status_code == 201

    set_today(date(2026, 2, 1))
    response = visit(client, cid)
    assert response.status_code == 400
    assert response.json()["detail"] == "Нет активного абонемента"
    assert client.get(f"/clients/{cid}").json()["active_membership"] is None


def test_expired_membership_with_visits_left_cannot_be_used(client, set_today):
    set_today(date(2026, 1, 1))
    customer = register(client)
    sell(client, customer["id"], 2)  # 8 занятий на 30 дней
    set_today(date(2026, 3, 1))
    assert visit(client, customer["id"]).status_code == 400


def test_visit_response_contains_visit_and_remaining(client):
    customer = register(client)
    sell(client, customer["id"], 2)
    body = visit(client, customer["id"]).json()
    assert body["remaining_visits"] == 7
    assert body["visit"]["client_id"] == customer["id"]
    assert body["visit"]["visited_at"].endswith("Z")  # время в UTC указано явно


# ---------- история посещений ----------


def test_history_is_newest_first(client):
    customer = register(client)
    cid = customer["id"]
    sell(client, cid, 3)
    ids = [visit(client, cid).json()["visit"]["id"] for _ in range(3)]
    history = client.get(f"/clients/{cid}/visits").json()
    assert [item["id"] for item in history] == list(reversed(ids))


def test_history_empty_for_new_client(client):
    customer = register(client)
    response = client.get(f"/clients/{customer['id']}/visits")
    assert response.status_code == 200
    assert response.json() == []


def test_history_contains_only_own_visits(client):
    first, second = register(client, "79990000001"), register(client, "79990000002", "Пётр")
    sell(client, first["id"], 3)
    sell(client, second["id"], 3)
    visit(client, first["id"])
    visit(client, second["id"])
    visit(client, second["id"])
    assert len(client.get(f"/clients/{first['id']}/visits").json()) == 1
    assert len(client.get(f"/clients/{second['id']}/visits").json()) == 2


# ---------- поиск по телефону (бонус) ----------


@pytest.mark.parametrize(
    "query", ["+79990000001", "79990000001", "89990000001", "+7 (999) 000-00-01"]
)
def test_search_by_phone_in_any_format(client, query):
    customer = register(client)
    register(client, "79990000002", "Пётр")
    response = client.get("/clients", params={"phone": query})
    assert response.status_code == 200
    assert [c["id"] for c in response.json()] == [customer["id"]]


def test_search_with_unencoded_plus_still_finds_client(client):
    """`?phone=+7999...` без кодирования: сервер видит пробел вместо плюса."""
    customer = register(client)
    response = client.get("/clients?phone=+79990000001")
    assert [c["id"] for c in response.json()] == [customer["id"]]


def test_search_not_found_returns_empty_list(client):
    register(client)
    response = client.get("/clients", params={"phone": "79991112233"})
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize("phone", ["abc", "123", ""])
def test_search_with_invalid_phone_returns_422(client, phone):
    assert client.get("/clients", params={"phone": phone}).status_code == 422


def test_list_clients_is_paginated(client):
    for i in range(5):
        register(client, f"7999000000{i}", f"Клиент {i}")
    page = client.get("/clients", params={"limit": 2, "offset": 2}).json()
    assert [c["name"] for c in page] == ["Клиент 2", "Клиент 3"]
    assert client.get("/clients", params={"limit": 0}).status_code == 422
    assert client.get("/clients", params={"limit": 1000}).status_code == 422
