import os
from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx2 import ASGITransport, AsyncClient, Client
from redis import Redis
from sqlalchemy import Engine, create_engine, make_url, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_session
from app.core.rate_limit import RateLimiter, get_rate_limiter
from app.main import app

BACKEND_DIR = Path(__file__).resolve().parents[1]
PASSWORD = "correct horse battery"


def register(client: TestClient, email: str) -> None:
    """Create an account. The client is then signed in as that user."""
    response = client.post(
        "/api/v1/auth/register", json={"name": "Test User", "email": email, "password": PASSWORD}
    )
    assert response.status_code == 201, response.text


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    """Migrate a separate `<database>_test` database, so tests never touch development data."""
    dev_url = make_url(str(get_settings().database_url))
    test_url = dev_url.set(database=f"{dev_url.database}_test")

    admin = create_engine(dev_url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        query = text("SELECT 1 FROM pg_database WHERE datname = :name")
        if connection.scalar(query, {"name": test_url.database}) is None:
            connection.execute(text(f'CREATE DATABASE "{test_url.database}"'))
    admin.dispose()

    config = Config(BACKEND_DIR / "alembic.ini", toml_file=BACKEND_DIR / "pyproject.toml")
    config.attributes["database_url"] = test_url.render_as_string(hide_password=False)
    command.upgrade(config, "head")

    engine = create_engine(test_url)
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    """Run each test in a transaction that is rolled back, even if services commit."""
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(
            connection, join_transaction_mode="create_savepoint", expire_on_commit=False
        ) as session:
            yield session
        transaction.rollback()


@pytest.fixture
def rate_limiter() -> Iterator[RateLimiter]:
    """Count attempts in Redis database 15, so tests never touch development data."""
    with Redis.from_url(str(get_settings().redis_url), db=15) as redis:
        redis.flushdb()
        yield RateLimiter(redis)
        redis.flushdb()


@pytest.fixture
def anyio_backend() -> str:
    """Run `@pytest.mark.anyio` tests on asyncio only."""
    return "asyncio"


@pytest.fixture
async def app_client() -> AsyncIterator[AsyncClient]:
    """Call the app in-process, without a database. Override the services that a test needs."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="https://testserver") as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture
def connected_app(session: Session, rate_limiter: RateLimiter) -> Iterator[FastAPI]:
    """The app, using the test database and Redis."""
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[get_rate_limiter] = lambda: rate_limiter
    yield app
    app.dependency_overrides.clear()


@pytest.fixture
def client(connected_app: FastAPI) -> Iterator[TestClient]:
    """A client that isn't signed in."""
    # HTTPS, because the session cookie is only sent over secure connections.
    with TestClient(connected_app, base_url="https://testserver") as client:
        yield client


@pytest.fixture
def user_client(client: TestClient) -> TestClient:
    """A client that is signed in."""
    register(client, "owner@example.com")
    return client


@pytest.fixture
def other_user_client(connected_app: FastAPI) -> Iterator[TestClient]:
    """A client that is signed in as a different user, with its own cookies."""
    with TestClient(connected_app, base_url="https://testserver") as client:
        register(client, "other@example.com")
        yield client


@pytest.fixture(scope="session")
def live_client() -> Iterator[Client]:
    """Call a running server over the network. Set TARGET_URL to choose which one."""
    with Client(base_url=os.getenv("TARGET_URL", "http://localhost:8000"), timeout=10) as client:
        yield client
