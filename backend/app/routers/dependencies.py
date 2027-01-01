"""Builds the services that routers depend on."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_session
from app.services.contact import ContactService
from app.services.health import HealthService

SessionDep = Annotated[Session, Depends(get_session)]


def get_contact_service(session: SessionDep) -> ContactService:
    return ContactService(session)


def get_health_service(session: SessionDep) -> HealthService:
    return HealthService(session)


ContactServiceDep = Annotated[ContactService, Depends(get_contact_service)]
HealthServiceDep = Annotated[HealthService, Depends(get_health_service)]
