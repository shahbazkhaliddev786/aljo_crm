"""Builds the services that routers depend on."""

from typing import Annotated, Any

from fastapi import Depends
from fastapi.security import APIKeyCookie
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_session
from app.models import User
from app.schemas.common import ErrorResponse
from app.services.auth import AuthService
from app.services.contact import ContactService
from app.services.health import HealthService

SESSION_COOKIE = "aljo_session"
UNAUTHORIZED: dict[int | str, dict[str, Any]] = {401: {"model": ErrorResponse}}

# auto_error is off because AuthService decides what to do about a missing token.
session_cookie = APIKeyCookie(name=SESSION_COOKIE, auto_error=False)

SessionDep = Annotated[Session, Depends(get_session)]
SessionTokenDep = Annotated[str | None, Depends(session_cookie)]


def get_auth_service(session: SessionDep) -> AuthService:
    return AuthService(session, get_settings().session_lifetime)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


def require_user(token: SessionTokenDep, service: AuthServiceDep) -> User:
    return service.authenticate(token)


CurrentUserDep = Annotated[User, Depends(require_user)]


def get_contact_service(session: SessionDep, user: CurrentUserDep) -> ContactService:
    return ContactService(session, owner_id=user.id)


def get_health_service(session: SessionDep) -> HealthService:
    return HealthService(session)


ContactServiceDep = Annotated[ContactService, Depends(get_contact_service)]
HealthServiceDep = Annotated[HealthService, Depends(get_health_service)]
