"""Errors raised by services.

Services know nothing about HTTP. The handlers registered here translate their
errors into responses, so routers don't need try/except blocks.
"""

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class ServiceError(Exception):
    """Base class for expected business errors."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class AuthenticationError(ServiceError):
    """The user isn't signed in, or their credentials are wrong."""


class NotFoundError(ServiceError):
    """The requested resource doesn't exist."""


class ConflictError(ServiceError):
    """The request clashes with existing data."""


class TooManyRequestsError(ServiceError):
    """The caller has to wait before trying again."""

    def __init__(self, message: str, retry_after: int) -> None:
        super().__init__(message)
        self.retry_after = retry_after


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    def handle_invalid_request(_: Request, exc: RequestValidationError) -> JSONResponse:
        # FastAPI's default includes the rejected input, which could be a password.
        errors = [
            {key: value for key, value in error.items() if key != "input"} for error in exc.errors()
        ]
        return JSONResponse(
            {"detail": jsonable_encoder(errors)}, status.HTTP_422_UNPROCESSABLE_CONTENT
        )

    @app.exception_handler(TooManyRequestsError)
    def handle_too_many_requests(_: Request, exc: TooManyRequestsError) -> JSONResponse:
        return JSONResponse(
            {"detail": exc.message},
            status.HTTP_429_TOO_MANY_REQUESTS,
            headers={"Retry-After": str(exc.retry_after)},
        )

    @app.exception_handler(AuthenticationError)
    def handle_unauthenticated(_: Request, exc: AuthenticationError) -> JSONResponse:
        return JSONResponse({"detail": exc.message}, status.HTTP_401_UNAUTHORIZED)

    @app.exception_handler(NotFoundError)
    def handle_not_found(_: Request, exc: NotFoundError) -> JSONResponse:
        return JSONResponse({"detail": exc.message}, status.HTTP_404_NOT_FOUND)

    @app.exception_handler(ConflictError)
    def handle_conflict(_: Request, exc: ConflictError) -> JSONResponse:
        return JSONResponse({"detail": exc.message}, status.HTTP_409_CONFLICT)
