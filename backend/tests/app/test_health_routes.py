from unittest.mock import create_autospec

import pytest
from httpx2 import AsyncClient

from app.main import app
from app.routers.dependencies import get_health_service
from app.schemas.health import ReadinessRead
from app.services.health import HealthService

pytestmark = [pytest.mark.unit, pytest.mark.anyio]


async def test_health(app_client: AsyncClient) -> None:
    response = await app_client.get("/health")
    assert (response.status_code, response.json()) == (200, {"status": "ok"})


@pytest.mark.parametrize(
    ("readiness", "status_code"),
    [
        (ReadinessRead(status="ok", database=True, redis=True), 200),
        (ReadinessRead(status="unavailable", database=True, redis=False), 503),
    ],
)
async def test_readiness(
    app_client: AsyncClient, readiness: ReadinessRead, status_code: int
) -> None:
    service = create_autospec(HealthService, instance=True)
    service.readiness.return_value = readiness
    app.dependency_overrides[get_health_service] = lambda: service

    response = await app_client.get("/health/ready")

    assert response.status_code == status_code
    assert response.json() == readiness.model_dump()
