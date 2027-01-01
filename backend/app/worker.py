from celery import Celery

from app.core.config import get_settings

redis_url = str(get_settings().redis_url)

celery_app = Celery("aljo_crm", broker=redis_url, backend=redis_url)
celery_app.conf.update(task_track_started=True, result_expires=3600)
# Finds the tasks in app/tasks. List new task modules in app/tasks/__init__.py.
celery_app.autodiscover_tasks(["app"])
