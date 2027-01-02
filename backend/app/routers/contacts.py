import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Query, status

from app.models import Contact
from app.routers.dependencies import BAD_REQUEST, UNAUTHORIZED, ContactServiceDep
from app.schemas.common import ErrorResponse, Page
from app.schemas.contact import ContactCreate, ContactRead, ContactUpdate

router = APIRouter(prefix="/contacts", tags=["contacts"], responses=UNAUTHORIZED)

# Far beyond any real list, and within what PostgreSQL accepts.
MAX_OFFSET = 2**31 - 1

NOT_FOUND: dict[int | str, dict[str, Any]] = {404: {"model": ErrorResponse}}
CONFLICT: dict[int | str, dict[str, Any]] = {409: {"model": ErrorResponse}}


@router.post(
    "",
    response_model=ContactRead,
    status_code=status.HTTP_201_CREATED,
    responses=BAD_REQUEST | CONFLICT,
)
def create_contact(data: ContactCreate, service: ContactServiceDep) -> Contact:
    return service.create(data)


@router.get("")
def list_contacts(
    service: ContactServiceDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=MAX_OFFSET)] = 0,
) -> Page[ContactRead]:
    return service.list(limit=limit, offset=offset)


@router.get("/{contact_id}", response_model=ContactRead, responses=NOT_FOUND)
def get_contact(contact_id: uuid.UUID, service: ContactServiceDep) -> Contact:
    return service.get(contact_id)


@router.patch(
    "/{contact_id}", response_model=ContactRead, responses=BAD_REQUEST | NOT_FOUND | CONFLICT
)
def update_contact(
    contact_id: uuid.UUID, data: ContactUpdate, service: ContactServiceDep
) -> Contact:
    return service.update(contact_id, data)


@router.delete("/{contact_id}", status_code=status.HTTP_204_NO_CONTENT, responses=NOT_FOUND)
def delete_contact(contact_id: uuid.UUID, service: ContactServiceDep) -> None:
    service.delete(contact_id)
