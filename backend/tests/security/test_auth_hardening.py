import base64
import json
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_token
from app.models import User, UserSession
from app.routers.dependencies import SESSION_COOKIE
from app.services.auth import LOGIN_WINDOW, LOGINS_PER_ACCOUNT
from tests.conftest import PASSWORD, register

URL = "/api/v1/auth"
CREDENTIALS = {"email": "owner@example.com", "password": PASSWORD}
PRIVILEGED = {"role": "admin", "is_admin": True, "is_superuser": True}
# A JWT with no signature, which badly configured servers accept.
UNSIGNED_JWT = (
    ".".join(
        base64.urlsafe_b64encode(json.dumps(part).encode()).decode().rstrip("=")
        for part in ({"alg": "none"}, {"sub": "1", "role": "admin"})
    )
    + "."
)
BAD_TOKENS = {
    "empty": "",
    "made up": "made-up",
    "right length": "A" * 43,
    "unsigned JWT": UNSIGNED_JWT,
    "SQL injection": "' OR '1'='1",
    "very long": "a" * 5000,
}

pytestmark = pytest.mark.security


def test_session_cookie_is_protected(client: TestClient) -> None:
    response = client.post(f"{URL}/register", json=CREDENTIALS | {"name": "Ada"})

    attributes = response.headers["set-cookie"].lower()
    for attribute in ("httponly", "secure", "samesite=lax", "path=/", "max-age=2592000"):
        assert attribute in attributes


def test_secrets_are_stored_hashed(user_client: TestClient, session: Session) -> None:
    token = user_client.cookies[SESSION_COOKIE]

    assert session.scalars(select(UserSession.token_hash)).one() == hash_token(token) != token
    assert session.scalars(select(User.password_hash)).one().startswith("$argon2id$")


@pytest.mark.parametrize("password", ["short", "a" * 129, "valid length \ud800"])
def test_validation_errors_do_not_repeat_the_password(client: TestClient, password: str) -> None:
    # Encoded by hand, because the test client can't send malformed Unicode.
    body = json.dumps(CREDENTIALS | {"name": "Ada", "password": password})
    response = client.post(
        f"{URL}/register", content=body, headers={"content-type": "application/json"}
    )

    assert response.status_code == 422
    (error,) = response.json()["detail"]
    assert error["loc"] == ["body", "password"]
    assert "input" not in error


@pytest.mark.parametrize("action", ["login", "register"])
def test_signing_in_again_ends_the_replaced_session(user_client: TestClient, action: str) -> None:
    replaced = user_client.cookies[SESSION_COOKIE]
    body = CREDENTIALS if action == "login" else {**CREDENTIALS, "name": "B", "email": "b@b.co"}
    assert user_client.post(f"{URL}/{action}", json=body).is_success
    assert user_client.get(f"{URL}/me").status_code == 200

    user_client.cookies.clear()
    user_client.cookies.set(SESSION_COOKIE, replaced)
    assert user_client.get(f"{URL}/me").status_code == 401


@pytest.mark.parametrize("email", [CREDENTIALS["email"], "nobody@example.com"])
def test_login_attempts_are_limited_per_account(user_client: TestClient, email: str) -> None:
    wrong = {"email": email, "password": "wrong"}
    for _ in range(LOGINS_PER_ACCOUNT):
        assert user_client.post(f"{URL}/login", json=wrong).status_code == 401

    # Even the right password has to wait, or guessing could carry on.
    response = user_client.post(f"{URL}/login", json=wrong | {"password": PASSWORD})
    assert response.status_code == 429
    assert 0 < int(response.headers["retry-after"]) <= LOGIN_WINDOW.total_seconds()


def test_successful_login_resets_the_account_limit(user_client: TestClient) -> None:
    for _ in range(2):
        for _ in range(LOGINS_PER_ACCOUNT - 1):
            user_client.post(f"{URL}/login", json=CREDENTIALS | {"password": "wrong"})
        assert user_client.post(f"{URL}/login", json=CREDENTIALS).status_code == 200


def test_attempts_are_limited_per_ip(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.services.auth.LOGINS_PER_IP", 2)
    monkeypatch.setattr("app.services.auth.REGISTRATIONS_PER_IP", 2)
    for action, allowed in [("login", 401), ("register", 201)]:
        codes = [
            client.post(
                f"{URL}/{action}",
                json={"name": "A", "email": f"{action}{n}@example.com", "password": PASSWORD},
            ).status_code
            for n in range(3)
        ]
        assert codes == [allowed, allowed, 429]


@pytest.mark.parametrize(
    "change", [{"password": "wrong password"}, {"email": "nobody@example.com"}]
)
def test_failed_logins_look_the_same(user_client: TestClient, change: dict[str, str]) -> None:
    user_client.cookies.clear()

    response = user_client.post(f"{URL}/login", json=CREDENTIALS | change)

    assert response.status_code == 401
    assert response.json() == {"detail": "Incorrect email or password"}
    assert "set-cookie" not in response.headers


def test_login_ignores_bodies_that_are_not_json(client: TestClient) -> None:
    """Other sites can send text/plain without a CORS check, so it must not be parsed as JSON."""
    register(client, CREDENTIALS["email"])
    body = f'{{"email": "{CREDENTIALS["email"]}", "password": "{PASSWORD}"}}'
    response = client.post(f"{URL}/login", content=body, headers={"content-type": "text/plain"})
    assert response.status_code == 422


@pytest.mark.parametrize("token", BAD_TOKENS.values(), ids=BAD_TOKENS.keys())
def test_forged_session_cookies_are_rejected(user_client: TestClient, token: str) -> None:
    user_client.cookies.clear()
    response = user_client.get(f"{URL}/me", headers={"cookie": f"{SESSION_COOKIE}={token}"})
    assert response.status_code == 401


def test_the_stored_hash_is_not_a_usable_token(user_client: TestClient, session: Session) -> None:
    """A leaked database must not let anyone sign in."""
    user_client.cookies.clear()
    user_client.cookies.set(SESSION_COOKIE, session.scalars(select(UserSession.token_hash)).one())
    assert user_client.get(f"{URL}/me").status_code == 401


def test_bearer_headers_are_not_accepted(user_client: TestClient) -> None:
    """Sessions come only from the cookie, so even a valid token is refused in a header."""
    valid = user_client.cookies[SESSION_COOKIE]
    user_client.cookies.clear()
    for value in ("Bearer", "Bearer ", f"Bearer {UNSIGNED_JWT}", f"Bearer {valid}"):
        response = user_client.get(f"{URL}/me", headers={"authorization": value})
        assert response.status_code == 401, value


def test_registration_ignores_privileged_fields(client: TestClient, session: Session) -> None:
    """Mass assignment (OWASP API3)."""
    chosen_id = str(uuid.uuid4())
    body = CREDENTIALS | {"name": "Eve"} | PRIVILEGED | {"id": chosen_id, "password_hash": "x"}

    response = client.post(f"{URL}/register", json=body)

    assert response.status_code == 201
    assert response.json().keys() == {"id", "name", "email"}
    user = session.scalars(select(User)).one()
    assert str(user.id) != chosen_id
    assert user.password_hash.startswith("$argon2id$")


def test_contacts_cannot_be_given_to_another_user(
    user_client: TestClient, other_user_client: TestClient
) -> None:
    """Mass assignment (OWASP API3): the owner always comes from the session."""
    other_id = other_user_client.get(f"{URL}/me").json()["id"]
    body = {"first_name": "Ada", "last_name": "Lovelace", "email": "ada@example.com"}
    forged = PRIVILEGED | {"owner_id": other_id}

    created = user_client.post("/api/v1/contacts", json=body | forged)
    assert created.status_code == 201
    updated = user_client.patch(f"/api/v1/contacts/{created.json()['id']}", json=forged)
    assert updated.status_code == 200

    assert user_client.get("/api/v1/contacts").json()["total"] == 1
    assert other_user_client.get("/api/v1/contacts").json()["total"] == 0
