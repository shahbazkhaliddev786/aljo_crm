import uuid
from typing import Any

import pytest
from fastapi.testclient import TestClient

URL = "/api/v1/contacts"
ADA = {"first_name": "Ada", "last_name": "Lovelace", "email": "ada@example.com"}


def create(client: TestClient, **overrides: Any) -> dict[str, Any]:
    response = client.post(URL, json=ADA | overrides)
    assert response.status_code == 201, response.text
    return response.json()


def test_create_and_get(client: TestClient) -> None:
    created = create(client, first_name="  Ada ", email="Ada@Example.com", company="Analytical")

    assert created["first_name"] == "Ada"
    assert created["email"] == "ada@example.com"
    assert created["phone"] is None
    assert client.get(f"{URL}/{created['id']}").json() == created


def test_duplicate_email_is_a_conflict(client: TestClient) -> None:
    create(client)

    response = client.post(URL, json=ADA | {"email": "ADA@example.com"})

    assert response.status_code == 409
    assert "ada@example.com" in response.json()["detail"]
    assert client.get(URL).json()["total"] == 1


@pytest.mark.parametrize("change", [{"email": "nope"}, {"first_name": "  "}])
def test_create_rejects_invalid_data(client: TestClient, change: dict[str, str]) -> None:
    assert client.post(URL, json=ADA | change).status_code == 422


def test_list_is_paginated(client: TestClient) -> None:
    ids = {create(client, email=f"{n}@example.com")["id"] for n in range(3)}

    first = client.get(URL, params={"limit": 2}).json()
    second = client.get(URL, params={"limit": 2, "offset": 2}).json()

    assert first["total"] == second["total"] == 3
    assert [len(first["items"]), len(second["items"])] == [2, 1]
    assert {contact["id"] for contact in first["items"] + second["items"]} == ids


def test_update_changes_only_the_given_fields(client: TestClient) -> None:
    created = create(client, phone="123", company="Analytical")

    updated = client.patch(f"{URL}/{created['id']}", json={"phone": None, "last_name": "King"})

    assert updated.status_code == 200
    expected = created | {"phone": None, "last_name": "King"}
    assert updated.json() | {"updated_at": None} == expected | {"updated_at": None}


def test_update_rejects_null_for_required_field(client: TestClient) -> None:
    created = create(client)
    assert client.patch(f"{URL}/{created['id']}", json={"email": None}).status_code == 422


def test_update_to_a_taken_email_is_a_conflict(client: TestClient) -> None:
    create(client)
    other = create(client, email="grace@example.com")

    response = client.patch(f"{URL}/{other['id']}", json={"email": ADA["email"]})

    assert response.status_code == 409


def test_delete(client: TestClient) -> None:
    created = create(client)

    assert client.delete(f"{URL}/{created['id']}").status_code == 204
    assert client.get(f"{URL}/{created['id']}").status_code == 404


@pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
def test_missing_contact_is_not_found(client: TestClient, method: str) -> None:
    body = {"first_name": "Ada"} if method == "PATCH" else None
    response = client.request(method, f"{URL}/{uuid.uuid4()}", json=body)

    assert response.status_code == 404
    assert response.json() == {"detail": "Contact not found"}
