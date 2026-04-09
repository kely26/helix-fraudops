from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.core.config import get_settings
from app.modules.cases.models import Case, CaseStatus
from app.modules.notifications.service import (
    create_stale_case_reminder_notification,
    has_recent_stale_case_reminder,
)
from app.worker.celery_app import celery_app
from app.worker.jobs.notifications import enqueue_notification_dispatch
from app.worker.runtime import RETRYABLE_EXCEPTIONS, submit_task, task_session
from app.worker.schemas import JobEnqueueResponse

QUEUE_NAME = get_settings().celery_cases_queue


@celery_app.task(
    name="cases.stale_case_reminders",
    bind=True,
    autoretry_for=RETRYABLE_EXCEPTIONS,
    retry_backoff=True,
    retry_jitter=True,
    retry_kwargs={"max_retries": 5},
)
def send_stale_case_reminders_task(
    self,
    stale_after_hours: int | None = None,
    batch_size: int | None = None,
) -> dict[str, int]:
    settings = get_settings()
    effective_stale_hours = stale_after_hours or settings.stale_case_reminder_age_hours
    effective_batch_size = batch_size or settings.stale_case_reminder_batch_size
    cutoff = datetime.now(timezone.utc) - timedelta(hours=effective_stale_hours)
    created_notification_ids: list[str] = []

    with task_session(self.name) as session:
        stale_cases = session.scalars(
            select(Case)
            .where(
                Case.status.in_(
                    [
                        CaseStatus.NEW.value,
                        CaseStatus.ACTIVE.value,
                        CaseStatus.PENDING_EXTERNAL_INFO.value,
                        CaseStatus.CONFIRMED_FRAUD.value,
                    ]
                ),
                Case.assigned_to_user_id.is_not(None),
                Case.updated_at <= cutoff,
            )
            .order_by(Case.updated_at.asc())
            .limit(effective_batch_size)
        ).all()

        for case in stale_cases:
            if has_recent_stale_case_reminder(
                session,
                case_id=case.id,
                dedup_hours=settings.stale_case_reminder_dedup_hours,
            ):
                continue
            event = create_stale_case_reminder_notification(session, case=case)
            if event is not None:
                created_notification_ids.append(event.id)

    for notification_id in created_notification_ids:
        enqueue_notification_dispatch(notification_id)

    return {"reminder_count": len(created_notification_ids)}


def enqueue_stale_case_reminders() -> JobEnqueueResponse:
    return submit_task(
        send_stale_case_reminders_task,
        queue=QUEUE_NAME,
        related_entity_type="case_reminders",
    )
