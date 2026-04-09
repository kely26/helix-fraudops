from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import Request
from sqlalchemy import Select, asc, desc, func, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import APIError
from app.core.pagination import Page, PageParams, build_page
from app.modules.alerts.models import Alert, AlertActionType, AlertEvent, AlertStatus
from app.modules.alerts.schemas import (
    AlertAssignRequest,
    AlertCloseRequest,
    AlertDetailResponse,
    AlertEscalateRequest,
    AlertResponse,
    AlertReviewRequest,
    AlertTimelineEventResponse,
    AlertUpdateRequest,
)
from app.modules.audit.service import record_audit_event
from app.modules.notifications.service import (
    create_alert_assignment_notification,
    create_alert_escalation_notification,
)
from app.modules.users.models import User, UserRole, UserStatus
from app.worker.jobs.notifications import enqueue_notification_dispatch

TERMINAL_ALERT_STATUSES = {
    AlertStatus.FALSE_POSITIVE.value,
    AlertStatus.CONFIRMED_FRAUD.value,
    AlertStatus.RESOLVED.value,
}
ALERT_SORT_FIELDS = {
    "created_at": Alert.created_at,
    "updated_at": Alert.updated_at,
    "detected_at": Alert.detected_at,
    "score": Alert.score,
    "severity": Alert.severity,
    "status": Alert.status,
}
ASSIGNABLE_ALERT_ROLES = {
    UserRole.ADMIN.value,
    UserRole.FRAUD_ANALYST.value,
    UserRole.INVESTIGATOR.value,
}


def _serialize_alert(alert: Alert) -> AlertResponse:
    return AlertResponse.model_validate(alert)


def _serialize_timeline_event(event: AlertEvent) -> AlertTimelineEventResponse:
    return AlertTimelineEventResponse.model_validate(event)


def _serialize_alert_detail(alert: Alert) -> AlertDetailResponse:
    return AlertDetailResponse(
        **AlertResponse.model_validate(alert).model_dump(),
        timeline=[_serialize_timeline_event(event) for event in alert.timeline_events],
    )


def _alert_audit_snapshot(alert: Alert) -> dict[str, Any]:
    return {
        "status": alert.status,
        "severity": alert.severity,
        "assigned_to_user_id": alert.assigned_to_user_id,
        "case_id": alert.case_id,
        "rule_code": alert.rule_code,
        "score": float(alert.score),
        "resolution_reason": alert.resolution_reason,
        "resolved_at": alert.resolved_at,
    }


def _build_sorted_query(base_query: Select[tuple[Alert]], params: PageParams) -> Select[tuple[Alert]]:
    sort_column = ALERT_SORT_FIELDS.get(params.sort_by, Alert.detected_at)
    order_expression = asc(sort_column) if params.sort_order == "asc" else desc(sort_column)
    return base_query.order_by(order_expression, Alert.detected_at.desc())


def _get_alert(
    db: Session,
    *,
    alert_id: str,
    include_timeline: bool = False,
) -> Alert:
    query = select(Alert).where(Alert.id == alert_id)
    if include_timeline:
        query = query.options(selectinload(Alert.timeline_events))
    alert = db.scalar(query)
    if not alert:
        raise APIError(status_code=404, code="alert_not_found", message="Alert was not found")
    return alert


def _validate_assignee(db: Session, user_id: str) -> User:
    user = db.scalar(select(User).where(User.id == user_id))
    if not user:
        raise APIError(status_code=404, code="assignee_not_found", message="Assignee was not found")
    if user.status != UserStatus.ACTIVE.value:
        raise APIError(status_code=400, code="assignee_inactive", message="Assignee is not active")
    if user.role not in ASSIGNABLE_ALERT_ROLES:
        raise APIError(
            status_code=400,
            code="assignee_role_invalid",
            message="Only admins, fraud analysts, or investigators may be assigned alerts",
        )
    return user


def _ensure_alert_is_actionable(alert: Alert, action: str) -> None:
    if alert.status in TERMINAL_ALERT_STATUSES:
        raise APIError(
            status_code=409,
            code="alert_not_actionable",
            message=f"Alert cannot be {action} once it is closed",
        )


def record_alert_timeline_event(
    db: Session,
    *,
    alert: Alert,
    action: str,
    actor_user_id: str | None = None,
    previous_status: str | None = None,
    new_status: str | None = None,
    note: str | None = None,
    event_metadata: dict[str, Any] | None = None,
) -> AlertEvent:
    event = AlertEvent(
        alert_id=alert.id,
        actor_user_id=actor_user_id,
        action=action,
        previous_status=previous_status,
        new_status=new_status,
        note=note,
        event_metadata=event_metadata or {},
        occurred_at=datetime.now(timezone.utc),
    )
    db.add(event)
    db.flush()
    return event


def list_alerts(
    db: Session,
    *,
    params: PageParams,
    severity: str | None = None,
    status: str | None = None,
    assigned_to_user_id: str | None = None,
    customer_id: str | None = None,
    account_id: str | None = None,
    rule_code: str | None = None,
    min_score: float | None = None,
    max_score: float | None = None,
) -> Page[AlertResponse]:
    filters = []
    if severity:
        filters.append(Alert.severity == severity)
    if status:
        filters.append(Alert.status == status)
    if assigned_to_user_id:
        filters.append(Alert.assigned_to_user_id == assigned_to_user_id)
    if customer_id:
        filters.append(Alert.customer_id == customer_id)
    if account_id:
        filters.append(Alert.account_id == account_id)
    if rule_code:
        filters.append(Alert.rule_code == rule_code)
    if min_score is not None:
        filters.append(Alert.score >= min_score)
    if max_score is not None:
        filters.append(Alert.score <= max_score)

    query = _build_sorted_query(select(Alert).where(*filters), params)
    records = db.scalars(query.offset(params.offset).limit(params.page_size)).all()
    total_items = db.scalar(select(func.count()).select_from(Alert).where(*filters)) or 0
    return build_page(
        items=[_serialize_alert(record) for record in records],
        total_items=total_items,
        params=params,
    )


def get_alert_detail(db: Session, *, alert_id: str) -> AlertDetailResponse:
    alert = _get_alert(db, alert_id=alert_id, include_timeline=True)
    return _serialize_alert_detail(alert)


def list_alert_timeline(db: Session, *, alert_id: str) -> list[AlertTimelineEventResponse]:
    _get_alert(db, alert_id=alert_id)
    events = db.scalars(
        select(AlertEvent)
        .where(AlertEvent.alert_id == alert_id)
        .order_by(AlertEvent.occurred_at.asc(), AlertEvent.id.asc())
    ).all()
    return [_serialize_timeline_event(event) for event in events]


def assign_alert(
    db: Session,
    *,
    alert_id: str,
    payload: AlertAssignRequest,
    actor_user_id: str,
    request: Request,
) -> AlertResponse:
    alert = _get_alert(db, alert_id=alert_id)
    _ensure_alert_is_actionable(alert, "assigned")
    assignee = _validate_assignee(db, payload.assigned_to_user_id)
    notification_event_id: str | None = None

    before_snapshot = _alert_audit_snapshot(alert)
    previous_status = alert.status
    previous_assignee_user_id = alert.assigned_to_user_id
    alert.assigned_to_user_id = assignee.id
    if alert.status == AlertStatus.OPEN.value:
        alert.status = AlertStatus.UNDER_REVIEW.value

    record_alert_timeline_event(
        db,
        alert=alert,
        action=AlertActionType.ASSIGNED.value,
        actor_user_id=actor_user_id,
        previous_status=previous_status,
        new_status=alert.status,
        note=payload.note,
        event_metadata={
            "previous_assignee_user_id": previous_assignee_user_id,
            "assigned_to_user_id": assignee.id,
        },
    )
    record_audit_event(
        db,
        action="alert.assigned",
        entity_type="alert",
        entity_id=alert.id,
        actor_user_id=actor_user_id,
        request=request,
        metadata={
            "previous_assignee_user_id": previous_assignee_user_id,
            "assigned_to_user_id": assignee.id,
            "previous_status": previous_status,
            "new_status": alert.status,
        },
        before_snapshot=before_snapshot,
        after_snapshot=_alert_audit_snapshot(alert),
        is_sensitive=True,
    )
    notification_event = create_alert_assignment_notification(db, alert=alert)
    if notification_event is not None:
        notification_event_id = notification_event.id
    db.commit()
    if notification_event_id:
        enqueue_notification_dispatch(notification_event_id)
    db.refresh(alert)
    return _serialize_alert(alert)


def review_alert(
    db: Session,
    *,
    alert_id: str,
    payload: AlertReviewRequest,
    actor_user_id: str,
    request: Request,
) -> AlertResponse:
    alert = _get_alert(db, alert_id=alert_id)
    _ensure_alert_is_actionable(alert, "moved to review")
    before_snapshot = _alert_audit_snapshot(alert)
    previous_status = alert.status
    alert.status = AlertStatus.UNDER_REVIEW.value

    record_alert_timeline_event(
        db,
        alert=alert,
        action=AlertActionType.STATUS_CHANGED.value,
        actor_user_id=actor_user_id,
        previous_status=previous_status,
        new_status=alert.status,
        note=payload.note,
        event_metadata={"transition": "under_review"},
    )
    record_audit_event(
        db,
        action="alert.review_started",
        entity_type="alert",
        entity_id=alert.id,
        actor_user_id=actor_user_id,
        request=request,
        metadata={"previous_status": previous_status, "new_status": alert.status},
        before_snapshot=before_snapshot,
        after_snapshot=_alert_audit_snapshot(alert),
        is_sensitive=True,
    )
    db.commit()
    db.refresh(alert)
    return _serialize_alert(alert)


def escalate_alert(
    db: Session,
    *,
    alert_id: str,
    payload: AlertEscalateRequest,
    actor_user_id: str,
    request: Request,
) -> AlertResponse:
    alert = _get_alert(db, alert_id=alert_id)
    _ensure_alert_is_actionable(alert, "escalated")
    notification_event_id: str | None = None
    before_snapshot = _alert_audit_snapshot(alert)
    previous_status = alert.status
    previous_assignee_user_id = alert.assigned_to_user_id

    if payload.assigned_to_user_id:
        assignee = _validate_assignee(db, payload.assigned_to_user_id)
        alert.assigned_to_user_id = assignee.id

    alert.status = AlertStatus.ESCALATED.value
    record_alert_timeline_event(
        db,
        alert=alert,
        action=AlertActionType.ESCALATED.value,
        actor_user_id=actor_user_id,
        previous_status=previous_status,
        new_status=alert.status,
        note=payload.reason,
        event_metadata={
            "previous_assignee_user_id": previous_assignee_user_id,
            "assigned_to_user_id": alert.assigned_to_user_id,
        },
    )
    record_audit_event(
        db,
        action="alert.escalated",
        entity_type="alert",
        entity_id=alert.id,
        actor_user_id=actor_user_id,
        request=request,
        metadata={
            "previous_status": previous_status,
            "new_status": alert.status,
            "reason": payload.reason,
            "assigned_to_user_id": alert.assigned_to_user_id,
        },
        before_snapshot=before_snapshot,
        after_snapshot=_alert_audit_snapshot(alert),
        is_sensitive=True,
    )
    notification_event = create_alert_escalation_notification(db, alert=alert)
    if notification_event is not None:
        notification_event_id = notification_event.id
    db.commit()
    if notification_event_id:
        enqueue_notification_dispatch(notification_event_id)
    db.refresh(alert)
    return _serialize_alert(alert)


def close_alert(
    db: Session,
    *,
    alert_id: str,
    payload: AlertCloseRequest,
    actor_user_id: str,
    request: Request,
) -> AlertResponse:
    alert = _get_alert(db, alert_id=alert_id)
    _ensure_alert_is_actionable(alert, "closed")
    before_snapshot = _alert_audit_snapshot(alert)
    previous_status = alert.status

    alert.status = payload.resolution_status
    alert.resolution_reason = payload.resolution_reason
    alert.resolved_at = datetime.now(timezone.utc)

    record_alert_timeline_event(
        db,
        alert=alert,
        action=AlertActionType.CLOSED.value,
        actor_user_id=actor_user_id,
        previous_status=previous_status,
        new_status=alert.status,
        note=payload.resolution_reason,
        event_metadata={"resolution_status": payload.resolution_status},
    )
    record_audit_event(
        db,
        action="alert.closed",
        entity_type="alert",
        entity_id=alert.id,
        actor_user_id=actor_user_id,
        request=request,
        metadata={
            "previous_status": previous_status,
            "new_status": alert.status,
            "resolution_reason": payload.resolution_reason,
        },
        before_snapshot=before_snapshot,
        after_snapshot=_alert_audit_snapshot(alert),
        is_sensitive=True,
    )
    db.commit()
    db.refresh(alert)
    return _serialize_alert(alert)


def update_alert(
    db: Session,
    *,
    alert_id: str,
    payload: AlertUpdateRequest,
    actor_user_id: str,
    request: Request,
) -> AlertResponse:
    alert = _get_alert(db, alert_id=alert_id)
    metadata = payload.model_dump(exclude_none=True, exclude_unset=True)
    before_snapshot = _alert_audit_snapshot(alert)
    previous_status = alert.status
    previous_assignee_user_id = alert.assigned_to_user_id

    if payload.assigned_to_user_id is not None:
        assignee = _validate_assignee(db, payload.assigned_to_user_id)
        alert.assigned_to_user_id = assignee.id

    if payload.status is not None:
        alert.status = payload.status
        if payload.status in TERMINAL_ALERT_STATUSES:
            if not payload.resolution_reason:
                raise APIError(
                    status_code=400,
                    code="resolution_reason_required",
                    message="A resolution reason is required for terminal alert states",
                )
            alert.resolved_at = datetime.now(timezone.utc)
            alert.resolution_reason = payload.resolution_reason
        elif alert.resolved_at is not None:
            alert.resolved_at = None
            alert.resolution_reason = None

    if payload.case_id is not None:
        alert.case_id = payload.case_id
    if payload.resolution_reason is not None and alert.status in TERMINAL_ALERT_STATUSES:
        alert.resolution_reason = payload.resolution_reason

    if payload.status is not None or payload.assigned_to_user_id is not None:
        record_alert_timeline_event(
            db,
            alert=alert,
            action=AlertActionType.STATUS_CHANGED.value
            if payload.status is not None
            else AlertActionType.ASSIGNED.value,
            actor_user_id=actor_user_id,
            previous_status=previous_status,
            new_status=alert.status,
            note=payload.note,
            event_metadata={
                "previous_assignee_user_id": previous_assignee_user_id,
                "assigned_to_user_id": alert.assigned_to_user_id,
                "case_id": alert.case_id,
            },
        )

    record_audit_event(
        db,
        action="alert.updated",
        entity_type="alert",
        entity_id=alert.id,
        actor_user_id=actor_user_id,
        request=request,
        metadata=metadata,
        before_snapshot=before_snapshot,
        after_snapshot=_alert_audit_snapshot(alert),
        is_sensitive=True,
    )
    db.commit()
    db.refresh(alert)
    return _serialize_alert(alert)
