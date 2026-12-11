"""Celery app: Redis broker/backend, task routing by queue."""
from celery import Celery
from ..core.config import settings

celery_app = Celery("youtube_ai", broker=settings.celery_broker_url, backend=settings.celery_result_backend)
celery_app.conf.update(
    task_serializer="json", result_serializer="json", accept_content=["json"],
    timezone="UTC", enable_utc=True, task_track_started=True,
    task_routes={"app.workers.tasks.run_research_task": {"queue": "research"},
                 "app.workers.tasks.run_render_task": {"queue": "render"},
                 "app.workers.tasks.run_upload_task": {"queue": "upload"}},
)
