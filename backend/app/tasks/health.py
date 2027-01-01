from app.worker import celery_app


@celery_app.task(name="health.ping")  # type: ignore[untyped-decorator]
def ping() -> str:
    """Confirm that a worker is consuming tasks."""
    return "pong"
