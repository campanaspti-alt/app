from celery import Celery
from celery.schedules import crontab
from config import settings

celery_app = Celery(
    "pti_analytics",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    worker_prefetch_multiplier=1,
)

celery_app.conf.beat_schedule = {
    "sync-all-clients-every-6h": {
        "task": "tasks.sync_all_clients",
        "schedule": crontab(minute=0, hour="*/6"),
    },
    "send-scheduled-reports-daily": {
        "task": "tasks.send_scheduled_reports",
        "schedule": crontab(minute=0, hour=8),
    },
    "renew-meta-tokens": {
        "task": "tasks.renew_meta_tokens",
        "schedule": crontab(minute=0, hour=2),
    },
}
