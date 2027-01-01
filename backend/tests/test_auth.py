import json
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.rate_limit import create_rate_limiter, get_rate_limiter
from app.core.security import hash_token
from app.main import app
from app.models import User, UserSession
from app.routers.dependencies import SESSION_COOKIE
from app.services.auth import LOGIN_WINDOW, LOGINS_PER_ACCOUNT
from tests.conftest import PASSWORD, register

URL = "/api/v1/auth"
CREDENTIALS = {"email": "owner@example.com", "password": PASSWORD}


def test_register_signs_in(client: TestClient) -> None:
    response = client.post(
        f"{URL}/register", json=CREDENTIALS | {"name": " Ada ", "email": "Owner@Example.com"}
    )

    assert response.status_code == 201
    user = response.json()
    assert user.keys() == {"id", "name", "email"}
    assert (user["name"], user["email"]) == ("Ada", "owner@example.com")
    assert client.get(f"{URL}/me").json() == user


def test_session_cookie_is_protected(client: TestClient) -> None:
    response = client.post(f"{URL}/register", json=CREDENTIALS | {"name": "Ada"})

    attributes = response.headers["set-cookie"].lower()
    for attribute in ("httponly", "secure", "samesite=lax", "path=/", "max-age=2592000"):
        assert attribute in attributes


def test_secrets_are_stored_hashed(user_client: TestClient, session: Session) -> None:
    token = user_client.cookies[SESSION_COOKIE]

    assert session.scalars(select(UserSession.token_hash)).one() == hash_token(token) != token
    assert session.scalars(select(User.password_hash)).one().startswith("$argon2id$")


def test_register_rejects_a_taken_email(user_client: TestClient) -> None:
    response = user_client.post(
        f"{URL}/register", json=CREDENTIALS | {"name": "Eve", "email": "OWNER@example.com"}
    )
    assert response.status_code == 409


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


def test_register_rejects_a_nul_character(client: TestClient) -> None:
    response = client.post(f"{URL}/register", json=CREDENTIALS | {"name": "a\0b"})
    assert response.status_code == 422


@pytest.mark.parametrize("action", ["login", "register"])
def test_signing_in_again_ends_the_replaced_session(user_client: TestClient, action: str) -> None:
    replaced = user_client.cookies[SESSION_COOKIE]
    body = CREDENTIALS if action == "login" else {**CREDENTIALS, "name": "B", "email": "b@b.co"}
    assert user_client.post(f"{URL}/{action}", json=body).is_success
    assert user_client.get(f"{URL}/me").status_code == 200

    user_client.cookies.clear()
    user_client.cookies.set(SESSION_COOKIE, replaced)
    assert user_client.get(f"{URL}/me").status_code == 401


def test_failed_login_keeps_the_current_session(user_client: TestClient) -> None:
    user_client.post(f"{URL}/login", json=CREDENTIALS | {"password": "wrong"})
    assert user_client.get(f"{URL}/me").status_code == 200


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


def test_sign_in_works_while_redis_is_down(user_client: TestClient) -> None:
    unreachable = create_rate_limiter("redis://localhost:1")
    app.dependency_overrides[get_rate_limiter] = lambda: unreachable
    assert user_client.post(f"{URL}/login", json=CREDENTIALS).status_code == 200


def test_login(user_client: TestClient) -> None:
    user_client.cookies.clear()
    assert user_client.get(f"{URL}/me").status_code == 401

    assert user_client.post(f"{URL}/login", json=CREDENTIALS).status_code == 200
    assert user_client.get(f"{URL}/me").json()["email"] == CREDENTIALS["email"]


@pytest.mark.parametrize(
    "change", [{"password": "wrong password"}, {"email": "nobody@example.com"}]
)
def test_failed_logins_look_the_same(user_client: TestClient, change: dict[str, str]) -> None:
    user_client.cookies.clear()

    response = user_client.post(f"{URL}/login", json=CREDENTIALS | change)

    assert response.status_code == 401
    assert response.json() == {"detail": "Incorrect email or password"}
    assert "set-cookie" not in response.headers


def test_logout_revokes_only_this_session(user_client: TestClient) -> None:
    first = user_client.cookies[SESSION_COOKIE]
    user_client.cookies.clear()  # Sign in again as if from another device.
    user_client.post(f"{URL}/login", json=CREDENTIALS)
    second = user_client.cookies[SESSION_COOKIE]

    assert user_client.post(f"{URL}/logout").status_code == 204
    assert SESSION_COOKIE not in user_client.cookies

    # A copied token stops working too, because the server has forgotten it.
    for token, status_code in [(second, 401), (first, 200)]:
        user_client.cookies.clear()
        user_client.cookies.set(SESSION_COOKIE, token)
        assert user_client.get(f"{URL}/me").status_code == status_code


def test_logout_without_a_session(client: TestClient) -> None:
    assert client.post(f"{URL}/logout").status_code == 204


def test_expired_session_is_rejected_then_cleaned_up(
    user_client: TestClient, session: Session
) -> None:
    user_session = session.scalars(select(UserSession)).one()
    user_session.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    session.commit()
    assert user_client.get(f"{URL}/me").status_code == 401

    user_client.post(f"{URL}/login", json=CREDENTIALS)
    assert session.scalar(select(func.count(UserSession.id))) == 1


def test_unknown_token_is_rejected(client: TestClient) -> None:
    client.cookies.set(SESSION_COOKIE, "made-up")
    assert client.get(f"{URL}/me").status_code == 401


def test_login_ignores_bodies_that_are_not_json(client: TestClient) -> None:
    """Other sites can send text/plain without a CORS check, so it must not be parsed as JSON."""
    register(client, CREDENTIALS["email"])
    body = f'{{"email": "{CREDENTIALS["email"]}", "password": "{PASSWORD}"}}'
    response = client.post(f"{URL}/login", content=body, headers={"content-type": "text/plain"})
    assert response.status_code == 422
