from __future__ import annotations

from datetime import timedelta

from celery import Celery
from celery.schedules import crontab

from app.core.config import get_settings
from app.core.logging import configure_logging

configure_logging()
settings = get_settings()

celery_app = Celery(
    "helix_fraud_monitoring",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        "app.worker.jobs.transactions",
        "app.worker.jobs.notifications",
        "app.worker.jobs.reports",
        "app.worker.jobs.risk",
        "app.worker.jobs.cases",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_always_eager=settings.async_tasks_eager,
    task_track_started=True,
    worker_prefetch_multiplier=settings.celery_worker_prefetch_multiplier,
    task_soft_time_limit=settings.celery_task_soft_time_limit_seconds,
    task_time_limit=settings.celery_task_time_limit_seconds,
    timezone="UTC",
    enable_utc=True,
    task_default_queue=settings.celery_default_queue,
    task_routes={
        "transactions.evaluate": {"queue": settings.celery_transactions_queue},
        "transactions.evaluate_bulk": {"queue": settings.celery_transactions_queue},
        "notifications.dispatch": {"queue": settings.celery_notifications_queue},
        "notifications.dispatch_pending": {"queue": settings.celery_notifications_queue},
        "reports.generate_daily": {"queue": settings.celery_reports_queue},
        "risk.recompute_recent": {"queue": settings.celery_risk_queue},
        "cases.stale_case_reminders": {"queue": settings.celery_cases_queue},
    },
    beat_schedule={
        "dispatch-pending-notifications": {
            "task": "notifications.dispatch_pending",
            "schedule": timedelta(minutes=settings.notification_dispatch_interval_minutes),
        },
        "recompute-recent-risk-scores": {
            "task": "risk.recompute_recent",
            "schedule": timedelta(minutes=settings.risk_recompute_interval_minutes),
        },
        "send-stale-case-reminders": {
            "task": "cases.stale_case_reminders",
            "schedule": timedelta(minutes=settings.stale_case_reminder_interval_minutes),
        },
        "generate-daily-dashboard-report": {
            "task": "reports.generate_daily",
            "schedule": crontab(
                hour=settings.daily_report_hour_utc,
                minute=settings.daily_report_minute_utc,
            ),
        },
    },
)
