from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import APIError
from app.core.logging import get_logger
from app.modules.alerts.models import Alert
from app.modules.cases.models import Case, CaseStatus
from app.modules.notifications.models import (
    NotificationChannel,
    NotificationEvent,
    NotificationEventType,
    NotificationStatus,
)
from app.modules.notifications.providers import NotificationProviderError, get_notification_provider
from app.modules.notifications.schemas import NotificationDispatchResult, ProviderSendRequest
from app.modules.notifications.templates import template_registry
from app.modules.users.models import User

logger = get_logger("app.notifications")

STALE_CASE_REMINDER_TEMPLATE_KEY = "stale_case_reminder"
ALERT_ASSIGNMENT_TEMPLATE_KEY = "alert_assignment"
ALERT_ESCALATION_TEMPLATE_KEY = "alert_escalation"
CASE_ASSIGNMENT_TEMPLATE_KEY = "case_assignment"
CASE_ESCALATION_TEMPLATE_KEY = "case_escalation"
ESCALATED_CASE_STATUSES = {
    CaseStatus.PENDING_EXTERNAL_INFO.value,
    CaseStatus.CONFIRMED_FRAUD.value,
}
TERMINAL_NOTIFICATION_STATUSES = {
    NotificationStatus.DELIVERED.value,
    NotificationStatus.CANCELLED.value,
}


def _merge_delivery_metadata(
    existing: dict[str, Any] | None,
    updates: dict[str, Any] | None,
) -> dict[str, Any]:
    merged = dict(existing or {})
    merged.update(updates or {})
    return merged


def _compute_retry_delay_seconds(attempt_count: int) -> int:
    settings = get_settings()
    base_delay = settings.notification_retry_base_delay_seconds
    max_delay = settings.notification_retry_max_delay_seconds
    calculated = base_delay * max(1, 2 ** max(attempt_count - 1, 0))
    return min(calculated, max_delay)


def _recipient_destinations_for_user(
    user: User,
    *,
    sms_destination: str | None = None,
) -> list[tuple[str, str]]:
    destinations: list[tuple[str, str]] = []
    if user.email:
        destinations.append((NotificationChannel.EMAIL.value, user.email))
    phone_number = sms_destination or getattr(user, "phone_number", None)
    if phone_number:
        destinations.append((NotificationChannel.SMS.value, phone_number))
    return destinations


def create_notification_event(
    db: Session,
    *,
    event_type: str,
    channel: str,
    destination: str,
    subject: str | None = None,
    payload: dict[str, Any] | None = None,
    template_key: str | None = None,
    recipient_user_id: str | None = None,
    alert_id: str | None = None,
    case_id: str | None = None,
    scheduled_at: datetime | None = None,
    delivery_metadata: dict[str, Any] | None = None,
    max_attempts: int | None = None,
) -> NotificationEvent:
    settings = get_settings()
    event = NotificationEvent(
        event_type=event_type,
        channel=channel,
        status=NotificationStatus.PENDING.value,
        recipient_user_id=recipient_user_id,
        alert_id=alert_id,
        case_id=case_id,
        destination=destination,
        subject=subject,
        template_key=template_key,
        payload=payload or {},
        delivery_metadata=delivery_metadata or {},
        max_attempts=max_attempts or settings.notification_max_attempts,
        scheduled_at=scheduled_at,
    )
    db.add(event)
    db.flush()
    return event


def _render_notification_event(event: NotificationEvent) -> tuple[str | None, str]:
    if event.template_key:
        rendered = template_registry.render(
            template_key=event.template_key,
            channel=event.channel,
            context=event.payload,
            fallback_subject=event.subject,
        )
        return rendered.subject, rendered.body

    body = event.payload.get("body") or event.payload.get("message") or event.rendered_body
    if not body:
        raise APIError(
            status_code=500,
            code="notification_body_missing",
            message="Notification event must have either a template or a message body.",
        )
    return event.subject, str(body)


def _create_user_notifications(
    db: Session,
    *,
    event_type: str,
    template_key: str,
    payload: dict[str, Any],
    recipients: list[User],
    alert_id: str | None = None,
    case_id: str | None = None,
    subject: str | None = None,
    sms_destination_overrides: dict[str, str] | None = None,
) -> list[NotificationEvent]:
    events: list[NotificationEvent] = []
    seen: set[tuple[str, str]] = set()
    sms_overrides = sms_destination_overrides or {}

    for recipient in recipients:
        for channel, destination in _recipient_destinations_for_user(
            recipient,
            sms_destination=sms_overrides.get(recipient.id),
        ):
            dedupe_key = (channel, destination)
            if dedupe_key in seen:
                continue
            seen.add(dedupe_key)
            event = create_notification_event(
                db,
                event_type=event_type,
                channel=channel,
                destination=destination,
                subject=subject,
                payload=payload,
                template_key=template_key,
                recipient_user_id=recipient.id,
                alert_id=alert_id,
                case_id=case_id,
            )
            events.append(event)
    return events


def create_alert_assignment_notification(db: Session, *, alert: Alert) -> NotificationEvent | None:
    if not alert.assigned_to_user_id:
        return None
    assignee = db.scalar(select(User).where(User.id == alert.assigned_to_user_id))
    if assignee is None:
        return None
    events = _create_user_notifications(
        db,
        event_type=NotificationEventType.ALERT_ASSIGNED.value,
        template_key=ALERT_ASSIGNMENT_TEMPLATE_KEY,
        subject=f"Alert assigned: {alert.title}",
        recipients=[assignee],
        alert_id=alert.id,
        payload={
            "alert_id": alert.id,
            "alert_title": alert.title,
            "severity": alert.severity,
            "status": alert.status,
            "rule_code": alert.rule_code,
        },
    )
    return events[0] if events else None


def create_alert_escalation_notification(db: Session, *, alert: Alert) -> NotificationEvent | None:
    if not alert.assigned_to_user_id:
        return None
    assignee = db.scalar(select(User).where(User.id == alert.assigned_to_user_id))
    if assignee is None:
        return None
    events = _create_user_notifications(
        db,
        event_type=NotificationEventType.ALERT_ESCALATED.value,
        template_key=ALERT_ESCALATION_TEMPLATE_KEY,
        subject=f"Alert escalated: {alert.title}",
        recipients=[assignee],
        alert_id=alert.id,
        payload={
            "alert_id": alert.id,
            "alert_title": alert.title,
            "severity": alert.severity,
            "status": alert.status,
            "rule_code": alert.rule_code,
        },
    )
    return events[0] if events else None


def create_case_assignment_notifications(db: Session, *, case: Case) -> list[NotificationEvent]:
    if not case.assigned_to_user_id:
        return []
    assignee = db.scalar(select(User).where(User.id == case.assigned_to_user_id))
    if assignee is None:
        return []
    return _create_user_notifications(
        db,
        event_type=NotificationEventType.CASE_ASSIGNED.value,
        template_key=CASE_ASSIGNMENT_TEMPLATE_KEY,
        subject=f"Case assigned: {case.case_number}",
        recipients=[assignee],
        case_id=case.id,
        payload={
            "case_id": case.id,
            "case_number": case.case_number,
            "case_title": case.title,
            "status": case.status,
            "priority": case.priority,
            "summary": case.summary,
        },
    )


def create_case_escalation_notifications(
    db: Session,
    *,
    case: Case,
    previous_status: str | None,
) -> list[NotificationEvent]:
    if case.status not in ESCALATED_CASE_STATUSES:
        return []

    recipients: list[User] = []
    if case.assigned_to_user_id:
        assignee = db.scalar(select(User).where(User.id == case.assigned_to_user_id))
        if assignee is not None:
            recipients.append(assignee)
    opener = db.scalar(select(User).where(User.id == case.opened_by_user_id))
    if opener is not None:
        recipients.append(opener)

    resolution_summary = (
        f"Resolution notes: {case.resolution_notes}"
        if case.resolution_notes
        else "Resolution notes: No resolution notes have been captured yet."
    )
    return _create_user_notifications(
        db,
        event_type=NotificationEventType.CASE_ESCALATED.value,
        template_key=CASE_ESCALATION_TEMPLATE_KEY,
        subject=f"Case escalation: {case.case_number}",
        recipients=recipients,
        case_id=case.id,
        payload={
            "case_id": case.id,
            "case_number": case.case_number,
            "case_title": case.title,
            "previous_status": previous_status or "none",
            "status": case.status,
            "priority": case.priority,
            "resolution_summary": resolution_summary,
        },
    )


def create_stale_case_reminder_notification(db: Session, *, case: Case) -> NotificationEvent | None:
    if not case.assigned_to_user_id:
        return None
    assignee = db.scalar(select(User).where(User.id == case.assigned_to_user_id))
    if assignee is None:
        return None
    events = _create_user_notifications(
        db,
        event_type=NotificationEventType.STALE_CASE_REMINDER.value,
        template_key=STALE_CASE_REMINDER_TEMPLATE_KEY,
        subject=f"Stale case reminder: {case.case_number}",
        recipients=[assignee],
        case_id=case.id,
        payload={
            "case_id": case.id,
            "case_number": case.case_number,
            "title": case.title,
            "status": case.status,
            "priority": case.priority,
            "updated_at": case.updated_at.isoformat(),
        },
    )
    return events[0] if events else None


def has_recent_stale_case_reminder(
    db: Session,
    *,
    case_id: str,
    dedup_hours: int,
) -> bool:
    cutoff = datetime.now(timezone.utc) - timedelta(hours=dedup_hours)
    existing = db.scalar(
        select(NotificationEvent.id).where(
            NotificationEvent.case_id == case_id,
            NotificationEvent.template_key == STALE_CASE_REMINDER_TEMPLATE_KEY,
            NotificationEvent.created_at >= cutoff,
        )
    )
    return existing is not None


def dispatch_notification_event(
    db: Session,
    *,
    notification_event_id: str,
) -> NotificationEvent | None:
    event = db.scalar(select(NotificationEvent).where(NotificationEvent.id == notification_event_id))
    if event is None:
        logger.warning("notification event missing during dispatch notification_event_id=%s", notification_event_id)
        return None

    now = datetime.now(timezone.utc)
    if event.status in TERMINAL_NOTIFICATION_STATUSES:
        logger.info(
            "notification already terminal notification_event_id=%s status=%s",
            event.id,
            event.status,
        )
        return event
    if event.status == NotificationStatus.FAILED.value and event.attempt_count >= event.max_attempts:
        logger.info(
            "notification exceeded retry budget notification_event_id=%s attempts=%s",
            event.id,
            event.attempt_count,
        )
        return event
    if event.scheduled_at and event.scheduled_at > now:
        logger.info(
            "notification not due yet notification_event_id=%s scheduled_at=%s",
            event.id,
            event.scheduled_at.isoformat(),
        )
        return event

    provider = get_notification_provider(event.channel)
    subject, body = _render_notification_event(event)

    event.status = NotificationStatus.QUEUED.value
    event.provider_key = provider.provider_key
    event.attempt_count += 1
    event.last_attempted_at = now
    event.rendered_subject = subject
    event.rendered_body = body

    try:
        receipt = provider.send(
            ProviderSendRequest(
                notification_event_id=event.id,
                destination=event.destination,
                channel=event.channel,
                subject=subject,
                body=body,
                metadata=event.payload,
            )
        )
    except NotificationProviderError as exc:
        event.last_error = str(exc)
        if exc.retryable and event.attempt_count < event.max_attempts:
            retry_delay_seconds = _compute_retry_delay_seconds(event.attempt_count)
            event.status = NotificationStatus.QUEUED.value
            event.scheduled_at = now + timedelta(seconds=retry_delay_seconds)
            event.delivery_metadata = _merge_delivery_metadata(
                event.delivery_metadata,
                {
                    "retryable": True,
                    "retry_delay_seconds": retry_delay_seconds,
                    "retry_scheduled_at": event.scheduled_at.isoformat(),
                    "last_failure_at": now.isoformat(),
                },
            )
        else:
            event.status = NotificationStatus.FAILED.value
            event.scheduled_at = None
            event.delivery_metadata = _merge_delivery_metadata(
                event.delivery_metadata,
                {
                    "retryable": exc.retryable,
                    "last_failure_at": now.isoformat(),
                },
            )
        db.flush()
        logger.warning(
            "notification dispatch failed notification_event_id=%s channel=%s retryable=%s attempts=%s",
            event.id,
            event.channel,
            exc.retryable,
            event.attempt_count,
        )
        return event

    event.status = receipt.final_status
    event.provider_message_id = receipt.provider_message_id
    event.sent_at = receipt.accepted_at
    event.delivered_at = receipt.delivered_at
    event.scheduled_at = None
    event.last_error = None
    event.delivery_metadata = _merge_delivery_metadata(
        event.delivery_metadata,
        {
            **receipt.metadata,
            "provider_status": receipt.final_status,
            "accepted_at": receipt.accepted_at.isoformat(),
            "delivered_at": receipt.delivered_at.isoformat() if receipt.delivered_at else None,
        },
    )
    db.flush()
    logger.info(
        "notification dispatched notification_event_id=%s event_type=%s channel=%s destination=%s provider=%s",
        event.id,
        event.event_type,
        event.channel,
        event.destination,
        event.provider_key,
    )
    return event


def build_dispatch_result(event: NotificationEvent) -> NotificationDispatchResult:
    return NotificationDispatchResult(
        notification_event_id=event.id,
        status=event.status,
        channel=event.channel,
        destination=event.destination,
        provider_key=event.provider_key,
        provider_message_id=event.provider_message_id,
        attempt_count=event.attempt_count,
        last_error=event.last_error,
        scheduled_at=event.scheduled_at,
        delivered_at=event.delivered_at,
    )
