"""Background tasks.

Keep tasks thin, like routers: open a session, call a service and return.
Import every task module here so the Celery worker registers it.
"""

from app.tasks import health

__all__ = ["health"]
