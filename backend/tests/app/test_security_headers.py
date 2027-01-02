import pytest
from httpx2 import AsyncClient

pytestmark = [pytest.mark.unit, pytest.mark.anyio]


@pytest.mark.parametrize(
    ("method", "path", "status_code"),
    [
        ("GET", "/health", 200),
        ("GET", "/openapi.json", 200),
        ("GET", "/api/v1/contacts", 401),
        ("GET", "/missing", 404),
        ("OPTIONS", "/api/v1/contacts", 200),  # A CORS preflight, which never reaches a route.
    ],
)
async def test_every_response_has_security_headers(
    app_client: AsyncClient, method: str, path: str, status_code: int
) -> None:
    preflight = {"origin": "http://localhost:3000", "access-control-request-method": "GET"}

    response = await app_client.request(method, path, headers=preflight)

    assert response.status_code == status_code
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["cross-origin-resource-policy"] == "same-origin"
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
