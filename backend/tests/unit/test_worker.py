import pytest

from app.tasks.health import ping
from app.worker import celery_app

pytestmark = pytest.mark.unit


def test_tasks_are_registered() -> None:
    celery_app.loader.import_default_modules()
    assert "health.ping" in celery_app.tasks


def test_broker_transport_is_installed() -> None:
    """Load the Redis transport without connecting, so a missing package fails here."""
    assert celery_app.connection_for_write().transport.driver_type == "redis"


def test_ping_task() -> None:
    assert ping() == "pong"
