from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.routing import APIRoute

from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.headers import SecurityHeadersMiddleware
from app.routers import auth, contacts, health


def operation_id(route: APIRoute) -> str:
    """Use the function name, which gives the generated frontend client readable names."""
    return route.name


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, generate_unique_id_function=operation_id)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    # Added last, so it also covers the responses that the CORS middleware sends itself.
    app.add_middleware(SecurityHeadersMiddleware)
    register_exception_handlers(app)

    api = APIRouter(prefix="/api/v1")
    api.include_router(auth.router)
    api.include_router(contacts.router)
    app.include_router(api)
    app.include_router(health.router)
    return app


app = create_app()
