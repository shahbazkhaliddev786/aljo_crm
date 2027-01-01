"""Who can reach what. There are no roles yet: add a role matrix here when there are."""

import uuid

import pytest
from fastapi.testclient import TestClient

from app.main import app

pytestmark = pytest.mark.security

URL = "/api/v1/contacts"
ADA = {"first_name": "Ada", "last_name": "Lovelace", "email": "ada@example.com"}
# Every other endpoint must need a session. Adding to this list should be a deliberate choice.
PUBLIC = {
    ("POST", "/api/v1/auth/register"),
    ("POST", "/api/v1/auth/login"),
    ("POST", "/api/v1/auth/logout"),
    ("GET", "/health"),
    ("GET", "/health/ready"),
}
ENDPOINTS = {
    (method.upper(), path) for path, methods in app.openapi()["paths"].items() for method in methods
}


def test_public_endpoints_exist() -> None:
    assert ENDPOINTS > PUBLIC


@pytest.mark.parametrize(("method", "path"), sorted(ENDPOINTS - PUBLIC))
def test_signed_out_requests_are_rejected(client: TestClient, method: str, path: str) -> None:
    """Covers new endpoints automatically, because it reads them from the API schema."""
    url = path.replace("{contact_id}", str(uuid.uuid4()))
    assert "{" not in url, "Add a value for this path's new parameter"

    response = client.request(method, url, json=ADA if method in {"POST", "PATCH"} else None)

    assert response.status_code == 401


@pytest.mark.parametrize(
    ("method", "body"), [("GET", None), ("PATCH", {"first_name": "Eve"}), ("DELETE", None)]
)
def test_users_cannot_reach_each_others_contacts(
    user_client: TestClient,
    other_user_client: TestClient,
    method: str,
    body: dict[str, str] | None,
) -> None:
    """IDOR (OWASP API1). The answer is the same as for a contact that doesn't exist."""
    contact = user_client.post(URL, json=ADA).json()
    url = f"{URL}/{contact['id']}"

    response = other_user_client.request(method, url, json=body)

    missing = other_user_client.request(method, f"{URL}/{uuid.uuid4()}", json=body)
    assert response.status_code == missing.status_code == 404
    assert response.json() == missing.json()
    assert user_client.get(url).json() == contact


def test_lists_show_only_the_users_own_contacts(
    user_client: TestClient, other_user_client: TestClient
) -> None:
    user_client.post(URL, json=ADA)
    assert other_user_client.get(URL).json()["total"] == 0
    # The same email is fine for a different owner, and doesn't reveal that it is taken.
    assert other_user_client.post(URL, json=ADA).status_code == 201
