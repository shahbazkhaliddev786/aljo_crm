"""Routes in isolation: the service is a mock, so these run without a database."""

import uuid
from datetime import UTC, datetime
from typing import Any
from unittest.mock import MagicMock, create_autospec

import pytest
from httpx2 import AsyncClient

from app.core.exceptions import (
    AuthenticationError,
    ConflictError,
    NotFoundError,
    ServiceError,
    TooManyRequestsError,
)
from app.main import app
from app.models import Contact
from app.routers.dependencies import get_contact_service
from app.schemas.common import Page
from app.schemas.contact import ContactCreate, ContactUpdate
from app.services.contact import ContactService

pytestmark = [pytest.mark.unit, pytest.mark.anyio]

URL = "/api/v1/contacts"
ADA = {"first_name": "Ada", "last_name": "Lovelace", "email": "ada@example.com"}
NOW = datetime(2027, 1, 1, tzinfo=UTC)


@pytest.fixture
def service(app_client: AsyncClient) -> MagicMock:
    service = create_autospec(ContactService, instance=True)
    app.dependency_overrides[get_contact_service] = lambda: service
    return service


async def test_create_passes_clean_data_to_the_service(
    app_client: AsyncClient, service: MagicMock
) -> None:
    contact = Contact(id=uuid.uuid4(), owner_id=uuid.uuid4(), created_at=NOW, updated_at=NOW, **ADA)
    service.create.return_value = contact

    response = await app_client.post(URL, json=ADA | {"first_name": " Ada "})

    assert response.status_code == 201
    assert response.json()["id"] == str(contact.id)
    assert "owner_id" not in response.json()
    service.create.assert_called_once_with(ContactCreate.model_validate(ADA))


async def test_list_uses_default_paging(app_client: AsyncClient, service: MagicMock) -> None:
    service.list.return_value = Page(items=[], total=0, limit=20, offset=0)

    assert (await app_client.get(URL)).status_code == 200

    service.list.assert_called_once_with(limit=20, offset=0)


async def test_update_keeps_track_of_which_fields_were_sent(
    app_client: AsyncClient, service: MagicMock
) -> None:
    contact_id = uuid.uuid4()
    service.update.side_effect = NotFoundError("Contact not found")

    await app_client.patch(f"{URL}/{contact_id}", json={"phone": None})

    service.update.assert_called_once_with(contact_id, ContactUpdate(phone=None))
    assert service.update.call_args.args[1].model_fields_set == {"phone"}


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("POST", "", {}),
        ("POST", "", ADA | {"email": "nope"}),
        ("PATCH", f"/{uuid.UUID(int=0)}", {"email": None}),
        ("GET", "/not-a-uuid", None),
        ("GET", "?limit=0", None),
        ("GET", "?limit=101", None),
        ("GET", "?offset=-1", None),
    ],
)
async def test_invalid_requests_never_reach_the_service(
    app_client: AsyncClient,
    service: MagicMock,
    method: str,
    path: str,
    body: dict[str, Any] | None,
) -> None:
    response = await app_client.request(method, URL + path, json=body)

    assert response.status_code == 422
    assert service.mock_calls == []


@pytest.mark.parametrize(
    ("error", "status_code"),
    [
        (AuthenticationError("No"), 401),
        (NotFoundError("No"), 404),
        (ConflictError("No"), 409),
        (TooManyRequestsError("No", retry_after=5), 429),
    ],
)
async def test_service_errors_become_responses(
    app_client: AsyncClient, service: MagicMock, error: ServiceError, status_code: int
) -> None:
    service.get.side_effect = error

    response = await app_client.get(f"{URL}/{uuid.uuid4()}")

    assert (response.status_code, response.json()) == (status_code, {"detail": "No"})
