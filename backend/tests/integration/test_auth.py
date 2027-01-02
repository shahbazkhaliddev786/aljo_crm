from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.rate_limit import create_rate_limiter, get_rate_limiter
from app.main import app
from app.models import UserSession
from app.routers.dependencies import SESSION_COOKIE
from tests.conftest import PASSWORD

URL = "/api/v1/auth"
CREDENTIALS = {"email": "owner@example.com", "password": PASSWORD}

pytestmark = pytest.mark.integration


def test_register_signs_in(client: TestClient) -> None:
    response = client.post(
        f"{URL}/register", json=CREDENTIALS | {"name": " Ada ", "email": "Owner@Example.com"}
    )

    assert response.status_code == 201
    user = response.json()
    assert user.keys() == {"id", "name", "email"}
    assert (user["name"], user["email"]) == ("Ada", "owner@example.com")
    assert client.get(f"{URL}/me").json() == user


def test_register_rejects_a_taken_email(user_client: TestClient) -> None:
    response = user_client.post(
        f"{URL}/register", json=CREDENTIALS | {"name": "Eve", "email": "OWNER@example.com"}
    )
    assert response.status_code == 409


def test_register_rejects_a_nul_character(client: TestClient) -> None:
    response = client.post(f"{URL}/register", json=CREDENTIALS | {"name": "a\0b"})
    assert response.status_code == 422


def test_failed_login_keeps_the_current_session(user_client: TestClient) -> None:
    user_client.post(f"{URL}/login", json=CREDENTIALS | {"password": "wrong"})
    assert user_client.get(f"{URL}/me").status_code == 200


def test_sign_in_works_while_redis_is_down(user_client: TestClient) -> None:
    unreachable = create_rate_limiter("redis://localhost:1")
    app.dependency_overrides[get_rate_limiter] = lambda: unreachable
    assert user_client.post(f"{URL}/login", json=CREDENTIALS).status_code == 200


def test_login(user_client: TestClient) -> None:
    user_client.cookies.clear()
    assert user_client.get(f"{URL}/me").status_code == 401

    assert user_client.post(f"{URL}/login", json=CREDENTIALS).status_code == 200
    assert user_client.get(f"{URL}/me").json()["email"] == CREDENTIALS["email"]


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
