from typing import Any

from fastapi import APIRouter, Response, status

from app.core.config import get_settings
from app.models import User
from app.routers.dependencies import (
    BAD_REQUEST,
    SESSION_COOKIE,
    UNAUTHORIZED,
    AuthServiceDep,
    ClientIPDep,
    CurrentUserDep,
    OptionalSessionTokenDep,
)
from app.schemas.auth import LoginRequest, RegisterRequest, UserRead
from app.schemas.common import ErrorResponse

TOO_MANY_REQUESTS: dict[int | str, dict[str, Any]] = {429: {"model": ErrorResponse}}

router = APIRouter(prefix="/auth", tags=["auth"])


def set_session_cookie(response: Response, token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=int(settings.session_lifetime.total_seconds()),
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
    )


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    responses=BAD_REQUEST | TOO_MANY_REQUESTS | {409: {"model": ErrorResponse}},
)
def register(
    data: RegisterRequest,
    service: AuthServiceDep,
    client_ip: ClientIPDep,
    token: OptionalSessionTokenDep,
    response: Response,
) -> User:
    """Create an account and sign in."""
    result = service.register(data, client_ip=client_ip, replaced_token=token)
    set_session_cookie(response, result.token)
    return result.user


@router.post(
    "/login", response_model=UserRead, responses=BAD_REQUEST | UNAUTHORIZED | TOO_MANY_REQUESTS
)
def login(
    data: LoginRequest,
    service: AuthServiceDep,
    client_ip: ClientIPDep,
    token: OptionalSessionTokenDep,
    response: Response,
) -> User:
    result = service.login(data, client_ip=client_ip, replaced_token=token)
    set_session_cookie(response, result.token)
    return result.user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(token: OptionalSessionTokenDep, service: AuthServiceDep, response: Response) -> None:
    service.logout(token)
    response.delete_cookie(
        SESSION_COOKIE, httponly=True, secure=get_settings().cookie_secure, samesite="lax"
    )


@router.get("/me", response_model=UserRead, responses=UNAUTHORIZED)
def get_current_user(user: CurrentUserDep) -> User:
    return user
