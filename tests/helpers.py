"""Короткие обёртки над API для читаемости тестов."""


def register(client, phone="79990000001", name="Иван Иванов"):
    response = client.post("/clients", json={"name": name, "phone": phone})
    assert response.status_code == 201, response.text
    return response.json()


def sell(client, client_id, plan_id):
    return client.post(f"/clients/{client_id}/memberships", json={"plan_id": plan_id})


def visit(client, client_id):
    return client.post(f"/clients/{client_id}/visits")
