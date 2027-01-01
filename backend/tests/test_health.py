import pytest
from fastapi.testclient import TestClient

from app.services.health import HealthService


def test_health(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}


@pytest.mark.parametrize(
    ("redis_up", "status_code", "status"), [(True, 200, "ok"), (False, 503, "unavailable")]
)
def test_readiness(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    redis_up: bool,
    status_code: int,
    status: str,
) -> None:
    monkeypatch.setattr(HealthService, "_redis_is_up", lambda self: redis_up)

    response = client.get("/health/ready")

    assert response.status_code == status_code
    assert response.json() == {"status": status, "database": True, "redis": redis_up}
