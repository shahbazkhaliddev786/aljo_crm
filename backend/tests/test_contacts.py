import uuid
from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.conftest import register

URL = "/api/v1/contacts"
ADA = {"first_name": "Ada", "last_name": "Lovelace", "email": "ada@example.com"}


def create(client: TestClient, **overrides: object) -> dict[str, Any]:
    response = client.post(URL, json=ADA | overrides)
    assert response.status_code == 201, response.text
    return response.json()


def test_create_and_get(user_client: TestClient) -> None:
    created = create(
        user_client, first_name="  Ada ", email="Ada@Example.com", company="Analytical"
    )

    assert created["first_name"] == "Ada"
    assert created["email"] == "ada@example.com"
    assert created["phone"] is None
    assert user_client.get(f"{URL}/{created['id']}").json() == created


def test_duplicate_email_is_a_conflict(user_client: TestClient) -> None:
    create(user_client)

    response = user_client.post(URL, json=ADA | {"email": "ADA@example.com"})

    assert response.status_code == 409
    assert "ada@example.com" in response.json()["detail"]
    assert user_client.get(URL).json()["total"] == 1


@pytest.mark.parametrize(
    "change",
    [
        {"email": "nope"},
        {"first_name": "  "},
        {"first_name": "a\0b"},
        {"phone": "1\0"},
        {"company": "\0"},
    ],
)
def test_create_rejects_invalid_data(user_client: TestClient, change: dict[str, str]) -> None:
    assert user_client.post(URL, json=ADA | change).status_code == 422


def test_list_is_paginated(user_client: TestClient) -> None:
    ids = {create(user_client, email=f"{n}@example.com")["id"] for n in range(3)}

    first = user_client.get(URL, params={"limit": 2}).json()
    second = user_client.get(URL, params={"limit": 2, "offset": 2}).json()

    assert first["total"] == second["total"] == 3
    assert [len(first["items"]), len(second["items"])] == [2, 1]
    assert {contact["id"] for contact in first["items"] + second["items"]} == ids


def test_update_changes_only_the_given_fields(user_client: TestClient) -> None:
    created = create(user_client, phone="123", company="Analytical")

    updated = user_client.patch(f"{URL}/{created['id']}", json={"phone": None, "last_name": "King"})

    assert updated.status_code == 200
    expected = created | {"phone": None, "last_name": "King"}
    assert updated.json() | {"updated_at": None} == expected | {"updated_at": None}


def test_update_rejects_null_for_required_field(user_client: TestClient) -> None:
    created = create(user_client)
    assert user_client.patch(f"{URL}/{created['id']}", json={"email": None}).status_code == 422


def test_update_to_a_taken_email_is_a_conflict(user_client: TestClient) -> None:
    create(user_client)
    other = create(user_client, email="grace@example.com")

    response = user_client.patch(f"{URL}/{other['id']}", json={"email": ADA["email"]})

    assert response.status_code == 409


def test_delete(user_client: TestClient) -> None:
    created = create(user_client)

    assert user_client.delete(f"{URL}/{created['id']}").status_code == 204
    assert user_client.get(f"{URL}/{created['id']}").status_code == 404


@pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
def test_missing_contact_is_not_found(user_client: TestClient, method: str) -> None:
    body = {"first_name": "Ada"} if method == "PATCH" else None
    response = user_client.request(method, f"{URL}/{uuid.uuid4()}", json=body)

    assert response.status_code == 404
    assert response.json() == {"detail": "Contact not found"}


def test_contacts_require_a_session(client: TestClient) -> None:
    contact = f"{URL}/{uuid.uuid4()}"
    for method, url in [
        ("GET", URL),
        ("POST", URL),
        ("GET", contact),
        ("PATCH", contact),
        ("DELETE", contact),
    ]:
        response = client.request(method, url, json=ADA if method in ("POST", "PATCH") else None)
        assert response.status_code == 401, f"{method} {url}"


def test_users_cannot_reach_each_others_contacts(user_client: TestClient) -> None:
    contact = create(user_client)
    url = f"{URL}/{contact['id']}"
    owner_cookies = dict(user_client.cookies)
    user_client.cookies.clear()

    register(user_client, "intruder@example.com")
    assert user_client.get(URL).json()["total"] == 0
    assert user_client.get(url).status_code == 404
    assert user_client.patch(url, json={"first_name": "Eve"}).status_code == 404
    assert user_client.delete(url).status_code == 404
    create(user_client)  # The same email is fine for a different owner.

    user_client.cookies.clear()
    user_client.cookies.update(owner_cookies)
    assert user_client.get(url).json() == contact
