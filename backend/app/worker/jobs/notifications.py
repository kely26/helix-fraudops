from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select

from app.core.config import get_settings
from app.modules.notifications.models import NotificationEvent, NotificationStatus
from app.modules.notifications.service import build_dispatch_result, dispatch_notification_event
from app.worker.celery_app import celery_app
from app.worker.runtime import RETRYABLE_EXCEPTIONS, submit_task, task_session
from app.worker.schemas import JobEnqueueResponse

QUEUE_NAME = get_settings().celery_notifications_queue


@celery_app.task(
    name="notifications.dispatch",
    bind=True,
    autoretry_for=RETRYABLE_EXCEPTIONS,
    retry_backoff=True,
    retry_jitter=True,
    retry_kwargs={"max_retries": 5},
)
def dispatch_notification_event_task(self, notification_event_id: str) -> dict[str, object] | None:
    with task_session(self.name) as session:
        event = dispatch_notification_event(session, notification_event_id=notification_event_id)
        if event is None:
            return None
        return build_dispatch_result(event).model_dump(mode="json")


@celery_app.task(
    name="notifications.dispatch_pending",
    bind=True,
    autoretry_for=RETRYABLE_EXCEPTIONS,
    retry_backoff=True,
    retry_jitter=True,
    retry_kwargs={"max_retries": 5},
)
def dispatch_pending_notification_events_task(self, limit: int = 100) -> dict[str, int]:
    dispatched = 0
    with task_session(self.name) as session:
        now = datetime.now(timezone.utc)
        pending_events = session.scalars(
            select(NotificationEvent)
            .where(
                NotificationEvent.status.in_(
                    [NotificationStatus.PENDING.value, NotificationStatus.QUEUED.value]
                ),
                (NotificationEvent.scheduled_at.is_(None) | (NotificationEvent.scheduled_at <= now)),
            )
            .order_by(NotificationEvent.created_at.asc())
            .limit(limit)
        ).all()
        for event in pending_events:
            dispatch_notification_event(session, notification_event_id=event.id)
            dispatched += 1
    return {"dispatched": dispatched}


def enqueue_notification_dispatch(notification_event_id: str) -> JobEnqueueResponse:
    return submit_task(
        dispatch_notification_event_task,
        queue=QUEUE_NAME,
        args=(notification_event_id,),
        related_entity_type="notification_event",
        related_entity_id=notification_event_id,
    )
