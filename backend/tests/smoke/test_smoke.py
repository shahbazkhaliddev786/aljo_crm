"""Quick checks for a deployed server. They only read, so they are safe in production."""

import pytest
from httpx2 import Client

pytestmark = pytest.mark.smoke


def test_server_is_running(live_client: Client) -> None:
    response = live_client.get("/health")
    assert (response.status_code, response.json()) == (200, {"status": "ok"})


def test_database_and_redis_are_reachable(live_client: Client) -> None:
    response = live_client.get("/health/ready")
    assert response.json() == {"status": "ok", "database": True, "redis": True}


@pytest.mark.parametrize("path", ["/api/v1/auth/me", "/api/v1/contacts"])
def test_private_data_needs_a_session(live_client: Client, path: str) -> None:
    """Looks up a session, so it also proves that the migrations have run."""
    response = live_client.get(path, headers={"cookie": "aljo_session=smoke-test"})
    assert response.status_code == 401
