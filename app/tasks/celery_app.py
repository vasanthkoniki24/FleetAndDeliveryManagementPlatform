from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "fleet_delivery",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "app.tasks.notification_tasks",
        "app.tasks.analytics_tasks",
        "app.tasks.geo_tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_routes={
        "app.tasks.notification_tasks.*": {"queue": "notifications"},
        "app.tasks.geo_tasks.*": {"queue": "geo"},
        "app.tasks.analytics_tasks.*": {"queue": "analytics"},
    },
    beat_schedule={
        "recompute-analytics-cache": {
            "task": "app.tasks.analytics_tasks.recompute_analytics_cache",
            "schedule": 300.0,
        },
        "detect-delayed-deliveries": {
            "task": "app.tasks.analytics_tasks.detect_delayed_deliveries",
            "schedule": 600.0,
        },
    },
)