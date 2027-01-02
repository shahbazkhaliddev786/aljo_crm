"""Builds the services that routers depend on."""

from typing import Annotated, Any

from fastapi import Depends, Request
from fastapi.security import APIKeyCookie
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_session
from app.core.rate_limit import RateLimiter, get_rate_limiter
from app.models import User
from app.schemas.common import ErrorResponse
from app.services.auth import AuthService
from app.services.contact import ContactService
from app.services.health import HealthService

SESSION_COOKIE = "aljo_session"
# FastAPI sends this when a request body can't be decoded.
BAD_REQUEST: dict[int | str, dict[str, Any]] = {400: {"model": ErrorResponse}}
UNAUTHORIZED: dict[int | str, dict[str, Any]] = {401: {"model": ErrorResponse}}

# auto_error is off because AuthService decides what to do about a missing token.
session_cookie = APIKeyCookie(name=SESSION_COOKIE, auto_error=False)

SessionDep = Annotated[Session, Depends(get_session)]
SessionTokenDep = Annotated[str | None, Depends(session_cookie)]


def get_optional_session_token(request: Request) -> str | None:
    """Read the session cookie on endpoints that also work signed out.

    Unlike SessionTokenDep, this doesn't mark the endpoint as needing a session in the API docs.
    """
    return request.cookies.get(SESSION_COOKIE)


OptionalSessionTokenDep = Annotated[str | None, Depends(get_optional_session_token)]


def get_client_ip(request: Request) -> str:
    """Behind a proxy, set FORWARDED_ALLOW_IPS so that Uvicorn reports the real address."""
    return request.client.host if request.client else "unknown"


ClientIPDep = Annotated[str, Depends(get_client_ip)]


def get_auth_service(
    session: SessionDep, rate_limiter: Annotated[RateLimiter, Depends(get_rate_limiter)]
) -> AuthService:
    return AuthService(session, rate_limiter, get_settings().session_lifetime)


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
