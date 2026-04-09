from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from fastapi import Request
from sqlalchemy import Select, asc, desc, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import APIError
from app.core.pagination import Page, PageParams, build_page
from app.modules.alerts.models import Alert, AlertActionType, AlertStatus
from app.modules.alerts.schemas import AlertResponse
from app.modules.alerts.service import record_alert_timeline_event
from app.modules.audit.service import record_audit_event
from app.modules.cases.models import (
    Case,
    CaseEvent,
    CaseEventActionType,
    CaseNote,
    CaseStatus,
    CaseTransactionLink,
)
from app.modules.cases.schemas import (
    CaseAssignRequest,
    CaseCreateFromAlertRequest,
    CaseCreateRequest,
    CaseDetailResponse,
    CaseEventResponse,
    CaseNoteCreateRequest,
    CaseNoteResponse,
    CaseResponse,
    CaseStatusUpdateRequest,
    CaseSummaryResponse,
    CaseTransactionAttachRequest,
    CaseTransactionResponse,
    CaseUpdateRequest,
)
from app.modules.notifications.service import (
    create_case_assignment_notifications,
    create_case_escalation_notifications,
)
from app.modules.transactions.models import Transaction
from app.modules.users.models import User, UserRole, UserStatus
from app.worker.jobs.notifications import enqueue_notification_dispatch

CASE_SORT_FIELDS = {
    "created_at": Case.created_at,
    "updated_at": Case.updated_at,
    "priority": Case.priority,
    "status": Case.status,
    "case_number": Case.case_number,
}
ASSIGNABLE_CASE_ROLES = {UserRole.ADMIN.value, UserRole.INVESTIGATOR.value}


def _to_float(value: Decimal | float | int | None) -> float:
    if value is None:
        return 0.0
    return float(value)


def _serialize_case(case: Case) -> CaseResponse:
    return CaseResponse.model_validate(case)


def _serialize_case_note(note: CaseNote) -> CaseNoteResponse:
    return CaseNoteResponse.model_validate(note)


def _serialize_case_event(event: CaseEvent) -> CaseEventResponse:
    return CaseEventResponse.model_validate(event)


def _serialize_case_transaction(link: CaseTransactionLink) -> CaseTransactionResponse:
    transaction = link.transaction
    return CaseTransactionResponse(
        id=link.id,
        transaction_id=link.transaction_id,
        linked_by_user_id=link.linked_by_user_id,
        note=link.note,
        created_at=link.created_at,
        external_transaction_id=transaction.external_transaction_id,
        transaction_type=transaction.transaction_type,
        status=transaction.status,
        currency=transaction.currency,
        amount=_to_float(transaction.amount),
        occurred_at=transaction.occurred_at,
        risk_score=_to_float(transaction.risk_score),
        risk_level=transaction.risk_level,
    )


def _latest_note_preview(case: Case) -> str | None:
    if not case.notes:
        return None
    note = max(case.notes, key=lambda item: item.created_at)
    return note.note_text[:160]


def _latest_event_at(case: Case) -> datetime | None:
    if not case.timeline_events:
        return None
    return max(event.occurred_at for event in case.timeline_events)


def _serialize_case_summary(case: Case) -> CaseSummaryResponse:
    return CaseSummaryResponse(
        **CaseResponse.model_validate(case).model_dump(),
        alert_count=len(case.alerts),
        related_transaction_count=len(case.related_transactions),
        note_count=len(case.notes),
        latest_note_preview=_latest_note_preview(case),
        latest_event_at=_latest_event_at(case),
    )


def _serialize_case_detail(case: Case) -> CaseDetailResponse:
    return CaseDetailResponse(
        **CaseResponse.model_validate(case).model_dump(),
        alerts=[AlertResponse.model_validate(alert) for alert in case.alerts],
        notes=[_serialize_case_note(note) for note in case.notes],
        related_transactions=[_serialize_case_transaction(link) for link in case.related_transactions],
        timeline=[_serialize_case_event(event) for event in case.timeline_events],
    )


def _case_audit_snapshot(case: Case) -> dict[str, object]:
    return {
        "case_number": case.case_number,
        "title": case.title,
        "summary": case.summary,
        "status": case.status,
        "priority": case.priority,
        "assigned_to_user_id": case.assigned_to_user_id,
        "resolution_notes": case.resolution_notes,
        "closed_at": case.closed_at,
    }


def _generate_case_number() -> str:
    return f"CASE-{datetime.now(timezone.utc):%Y%m%d}-{uuid4().hex[:6].upper()}"


def _case_priority_from_alert_severity(severity: str) -> str:
    if severity == "critical":
        return "critical"
    if severity == "high":
        return "high"
    if severity == "medium":
        return "medium"
    return "low"


def _build_case_query() -> Select[tuple[Case]]:
    return select(Case).options(
        selectinload(Case.alerts),
        selectinload(Case.notes),
        selectinload(Case.timeline_events),
        selectinload(Case.related_transactions).selectinload(CaseTransactionLink.transaction),
    )


def _apply_case_sort(query: Select[tuple[Case]], params: PageParams) -> Select[tuple[Case]]:
    sort_column = CASE_SORT_FIELDS.get(params.sort_by, Case.created_at)
    order_expression = asc(sort_column) if params.sort_order == "asc" else desc(sort_column)
    return query.order_by(order_expression, Case.created_at.desc())


def _get_case(db: Session, *, case_id: str) -> Case:
    case = db.scalar(_build_case_query().where(Case.id == case_id))
    if not case:
        raise APIError(status_code=404, code="case_not_found", message="Case was not found")
    return case


def _validate_case_assignee(db: Session, user_id: str) -> User:
    user = db.scalar(select(User).where(User.id == user_id))
    if not user:
        raise APIError(status_code=404, code="investigator_not_found", message="Investigator was not found")
    if user.status != UserStatus.ACTIVE.value:
        raise APIError(status_code=400, code="investigator_inactive", message="Investigator is not active")
    if user.role not in ASSIGNABLE_CASE_ROLES:
        raise APIError(
            status_code=400,
            code="investigator_role_invalid",
            message="Cases may only be assigned to investigators or administrators",
        )
    return user


def _resolve_transactions(db: Session, transaction_ids: list[str]) -> list[Transaction]:
    if not transaction_ids:
        return []
    transactions = db.scalars(select(Transaction).where(Transaction.id.in_(transaction_ids))).all()
    found_ids = {transaction.id for transaction in transactions}
    missing_ids = [transaction_id for transaction_id in transaction_ids if transaction_id not in found_ids]
    if missing_ids:
        raise APIError(
            status_code=404,
            code="case_transactions_not_found",
            message=f"Transactions not found: {', '.join(missing_ids)}",
        )
    return transactions


def _resolve_alerts(db: Session, alert_ids: list[str]) -> list[Alert]:
    if not alert_ids:
        return []
    alerts = db.scalars(select(Alert).where(Alert.id.in_(alert_ids))).all()
    found_ids = {alert.id for alert in alerts}
    missing_ids = [alert_id for alert_id in alert_ids if alert_id not in found_ids]
    if missing_ids:
        raise APIError(
            status_code=404,
            code="case_alerts_not_found",
            message=f"Alerts not found: {', '.join(missing_ids)}",
        )
    return alerts


def record_case_event(
    db: Session,
    *,
    case: Case,
    action: str,
    actor_user_id: str | None = None,
    previous_status: str | None = None,
    new_status: str | None = None,
    note: str | None = None,
    event_metadata: dict[str, object] | None = None,
) -> CaseEvent:
    event = CaseEvent(
        case_id=case.id,
        actor_user_id=actor_user_id,
        action=action,
        previous_status=previous_status,
        new_status=new_status,
        note=note,
        event_metadata=dict(event_metadata or {}),
        occurred_at=datetime.now(timezone.utc),
    )
    db.add(event)
    db.flush()
    return event


def _link_alerts_to_case(
    db: Session,
    *,
    case: Case,
    alerts: list[Alert],
    actor_user_id: str,
    note: str,
) -> list[str]:
    linked_alert_ids: list[str] = []
    for alert in alerts:
        if alert.case_id and alert.case_id != case.id:
            raise APIError(
                status_code=409,
                code="alert_already_linked",
                message=f"Alert {alert.id} is already linked to another case",
            )
        if alert.case_id == case.id:
            continue

        alert.case_id = case.id
        linked_alert_ids.append(alert.id)
        if case.assigned_to_user_id and not alert.assigned_to_user_id:
            alert.assigned_to_user_id = case.assigned_to_user_id
        if alert.status == AlertStatus.OPEN.value:
            previous_status = alert.status
            alert.status = AlertStatus.UNDER_REVIEW.value
            record_alert_timeline_event(
                db,
                alert=alert,
                action=AlertActionType.STATUS_CHANGED.value,
                actor_user_id=actor_user_id,
                previous_status=previous_status,
                new_status=alert.status,
                note=note,
                event_metadata={"case_id": case.id},
            )

    if linked_alert_ids:
        record_case_event(
            db,
            case=case,
            action=CaseEventActionType.ALERTS_LINKED.value,
            actor_user_id=actor_user_id,
            previous_status=None,
            new_status=case.status,
            note=note,
            event_metadata={"alert_ids": linked_alert_ids},
        )
    return linked_alert_ids


def _attach_transactions_to_case(
    db: Session,
    *,
    case: Case,
    transactions: list[Transaction],
    actor_user_id: str,
    note: str | None = None,
) -> list[str]:
    existing_transaction_ids = {link.transaction_id for link in case.related_transactions}
    attached_transaction_ids: list[str] = []
    for transaction in transactions:
        if transaction.id in existing_transaction_ids:
            continue
        db.add(
            CaseTransactionLink(
                case_id=case.id,
                transaction_id=transaction.id,
                linked_by_user_id=actor_user_id,
                note=note,
            )
        )
        attached_transaction_ids.append(transaction.id)

    db.flush()
    if attached_transaction_ids:
        record_case_event(
            db,
            case=case,
            action=CaseEventActionType.TRANSACTIONS_ATTACHED.value,
            actor_user_id=actor_user_id,
            previous_status=None,
            new_status=case.status,
            note=note,
            event_metadata={"transaction_ids": attached_transaction_ids},
        )
    return attached_transaction_ids


def list_cases(
    db: Session,
    *,
    params: PageParams,
    status: str | None = None,
    priority: str | None = None,
    assigned_to_user_id: str | None = None,
    q: str | None = None,
) -> Page[CaseSummaryResponse]:
    filters = []
    if status:
        filters.append(Case.status == status)
    if priority:
        filters.append(Case.priority == priority)
    if assigned_to_user_id:
        filters.append(Case.assigned_to_user_id == assigned_to_user_id)
    if q:
        pattern = f"%{q.strip()}%"
        filters.append(
            or_(
                Case.case_number.ilike(pattern),
                Case.title.ilike(pattern),
                Case.summary.ilike(pattern),
            )
        )

    query = _apply_case_sort(_build_case_query().where(*filters), params)
    records = db.scalars(query.offset(params.offset).limit(params.page_size)).all()
    total_items = db.scalar(select(func.count()).select_from(Case).where(*filters)) or 0
    return build_page(
        items=[_serialize_case_summary(record) for record in records],
        total_items=total_items,
        params=params,
    )


def get_case_detail(db: Session, *, case_id: str) -> CaseDetailResponse:
    return _serialize_case_detail(_get_case(db, case_id=case_id))


def get_case_summary(db: Session, *, case_id: str) -> CaseSummaryResponse:
    return _serialize_case_summary(_get_case(db, case_id=case_id))


def list_case_timeline(db: Session, *, case_id: str) -> list[CaseEventResponse]:
    case = _get_case(db, case_id=case_id)
    return [_serialize_case_event(event) for event in case.timeline_events]


def create_case(
    db: Session,
    *,
    payload: CaseCreateRequest,
    actor_user_id: str,
    request: Request,
) -> CaseResponse:
    assigned_to_user_id = None
    notification_event_ids: list[str] = []
    if payload.assigned_to_user_id:
        assigned_to_user_id = _validate_case_assignee(db, payload.assigned_to_user_id).id

    case = Case(
        case_number=_generate_case_number(),
        title=payload.title,
        summary=payload.summary,
        priority=payload.priority,
        status=CaseStatus.ACTIVE.value if assigned_to_user_id else CaseStatus.NEW.value,
        assigned_to_user_id=assigned_to_user_id,
        opened_by_user_id=actor_user_id,
    )
    db.add(case)
    db.flush()

    record_case_event(
        db,
        case=case,
        action=CaseEventActionType.CREATED.value,
        actor_user_id=actor_user_id,
        previous_status=None,
        new_status=case.status,
        note="Case created.",
        event_metadata={"assigned_to_user_id": assigned_to_user_id},
    )

    alerts = _resolve_alerts(db, payload.alert_ids)
    linked_alert_ids = _link_alerts_to_case(
        db,
        case=case,
        alerts=alerts,
        actor_user_id=actor_user_id,
        note="Alerts linked to investigation case.",
    )
    transactions = _resolve_transactions(db, payload.related_transaction_ids)
    attached_transaction_ids = _attach_transactions_to_case(
        db,
        case=case,
        transactions=transactions,
        actor_user_id=actor_user_id,
        note="Transactions attached during case creation.",
    )
    record_audit_event(
        db,
        action="case.created",
        entity_type="case",
        entity_id=case.id,
        actor_user_id=actor_user_id,
        request=request,
        metadata={
            "alert_ids": linked_alert_ids,
            "transaction_ids": attached_transaction_ids,
            "assigned_to_user_id": assigned_to_user_id,
        },
        after_snapshot=_case_audit_snapshot(case),
        is_sensitive=True,
    )
    if assigned_to_user_id:
        notification_event_ids = [
            event.id for event in create_case_assignment_notifications(db, case=case)
        ]
    db.commit()
    db.refresh(case)
    for notification_event_id in notification_event_ids:
        enqueue_notification_dispatch(notification_event_id)
    return _serialize_case(case)


def create_case_from_alert(
    db: Session,
    *,
    alert_id: str,
    payload: CaseCreateFromAlertRequest,
    actor_user_id: str,
    request: Request,
) -> CaseResponse:
    alert = db.scalar(select(Alert).where(Alert.id == alert_id))
    if not alert:
        raise APIError(status_code=404, code="alert_not_found", message="Alert was not found")
    if alert.case_id:
        raise APIError(
            status_code=409,
            code="alert_already_linked",
            message="Alert is already linked to a case",
        )

    assigned_to_user_id = None
    notification_event_ids: list[str] = []
    if payload.assigned_to_user_id:
        assigned_to_user_id = _validate_case_assignee(db, payload.assigned_to_user_id).id

    case = Case(
        case_number=_generate_case_number(),
        title=payload.title or f"Investigate alert {alert.rule_code}",
        summary=payload.summary or alert.description,
        priority=payload.priority or _case_priority_from_alert_severity(alert.severity),
        status=CaseStatus.ACTIVE.value if assigned_to_user_id else CaseStatus.NEW.value,
        assigned_to_user_id=assigned_to_user_id,
        opened_by_user_id=actor_user_id,
    )
    db.add(case)
    db.flush()

    record_case_event(
        db,
        case=case,
        action=CaseEventActionType.CREATED_FROM_ALERT.value,
        actor_user_id=actor_user_id,
        previous_status=None,
        new_status=case.status,
        note="Case created from fraud alert.",
        event_metadata={"alert_id": alert.id},
    )

    _link_alerts_to_case(
        db,
        case=case,
        alerts=[alert],
        actor_user_id=actor_user_id,
        note="Case created directly from alert.",
    )
    related_transaction_ids = [alert.transaction_id, *payload.related_transaction_ids]
    deduplicated_transaction_ids = list(dict.fromkeys(related_transaction_ids))
    transactions = _resolve_transactions(db, deduplicated_transaction_ids)
    attached_transaction_ids = _attach_transactions_to_case(
        db,
        case=case,
        transactions=transactions,
        actor_user_id=actor_user_id,
        note="Transactions attached from alert context.",
    )
    record_audit_event(
        db,
        action="case.created_from_alert",
        entity_type="case",
        entity_id=case.id,
        actor_user_id=actor_user_id,
        request=request,
        metadata={"alert_id": alert.id, "transaction_ids": attached_transaction_ids},
        after_snapshot=_case_audit_snapshot(case),
        is_sensitive=True,
    )
    if assigned_to_user_id:
        notification_event_ids = [
            event.id for event in create_case_assignment_notifications(db, case=case)
        ]
    db.commit()
    db.refresh(case)
    for notification_event_id in notification_event_ids:
        enqueue_notification_dispatch(notification_event_id)
    return _serialize_case(case)


def assign_case(
    db: Session,
    *,
    case_id: str,
    payload: CaseAssignRequest,
    actor_user_id: str,
    request: Request,
) -> CaseResponse:
    case = _get_case(db, case_id=case_id)
    assignee = _validate_case_assignee(db, payload.assigned_to_user_id)
    before_snapshot = _case_audit_snapshot(case)
    previous_status = case.status
    previous_assignee_user_id = case.assigned_to_user_id
    notification_event_ids: list[str] = []

    case.assigned_to_user_id = assignee.id
    if case.status == CaseStatus.NEW.value:
        case.status = CaseStatus.ACTIVE.value

    record_case_event(
        db,
        case=case,
        action=CaseEventActionType.ASSIGNED.value,
        actor_user_id=actor_user_id,
        previous_status=previous_status,
        new_status=case.status,
        note=payload.note,
        event_metadata={
            "previous_assignee_user_id": previous_assignee_user_id,
            "assigned_to_user_id": assignee.id,
        },
    )
    record_audit_event(
        db,
        action="case.assigned",
        entity_type="case",
        entity_id=case.id,
        actor_user_id=actor_user_id,
        request=request,
        metadata={
            "previous_assignee_user_id": previous_assignee_user_id,
            "assigned_to_user_id": assignee.id,
            "previous_status": previous_status,
            "new_status": case.status,
        },
        before_snapshot=before_snapshot,
        after_snapshot=_case_audit_snapshot(case),
        is_sensitive=True,
    )
    notification_event_ids = [event.id for event in create_case_assignment_notifications(db, case=case)]
    db.commit()
    db.refresh(case)
    for notification_event_id in notification_event_ids:
        enqueue_notification_dispatch(notification_event_id)
    return _serialize_case(case)


def update_case_status(
    db: Session,
    *,
    case_id: str,
    payload: CaseStatusUpdateRequest,
    actor_user_id: str,
    request: Request,
) -> CaseResponse:
    case = _get_case(db, case_id=case_id)
    before_snapshot = _case_audit_snapshot(case)
    previous_status = case.status
    notification_event_ids: list[str] = []
    case.status = payload.status
    if payload.resolution_notes is not None:
        case.resolution_notes = payload.resolution_notes
    if payload.status == CaseStatus.CLOSED.value:
        case.closed_at = datetime.now(timezone.utc)
    elif case.closed_at is not None:
        case.closed_at = None

    record_case_event(
        db,
        case=case,
        action=CaseEventActionType.STATUS_CHANGED.value,
        actor_user_id=actor_user_id,
        previous_status=previous_status,
        new_status=case.status,
        note=payload.note,
        event_metadata={"resolution_notes": payload.resolution_notes},
    )
    record_audit_event(
        db,
        action="case.status_changed",
        entity_type="case",
        entity_id=case.id,
        actor_user_id=actor_user_id,
        request=request,
        metadata={
            "previous_status": previous_status,
            "new_status": case.status,
            "resolution_notes": payload.resolution_notes,
        },
        before_snapshot=before_snapshot,
        after_snapshot=_case_audit_snapshot(case),
        is_sensitive=True,
    )
    notification_event_ids = [
        event.id
        for event in create_case_escalation_notifications(
            db,
            case=case,
            previous_status=previous_status,
        )
    ]
    db.commit()
    db.refresh(case)
    for notification_event_id in notification_event_ids:
        enqueue_notification_dispatch(notification_event_id)
    return _serialize_case(case)


def update_case(
    db: Session,
    *,
    case_id: str,
    payload: CaseUpdateRequest,
    actor_user_id: str,
    request: Request,
) -> CaseResponse:
    case = _get_case(db, case_id=case_id)
    before_snapshot = _case_audit_snapshot(case)
    updates = payload.model_dump(exclude_none=True, exclude_unset=True)
    for field, value in updates.items():
        setattr(case, field, value)

    record_case_event(
        db,
        case=case,
        action=CaseEventActionType.UPDATED.value,
        actor_user_id=actor_user_id,
        previous_status=case.status,
        new_status=case.status,
        note="Case metadata updated.",
        event_metadata=updates,
    )
    record_audit_event(
        db,
        action="case.updated",
        entity_type="case",
        entity_id=case.id,
        actor_user_id=actor_user_id,
        request=request,
        metadata=updates,
        before_snapshot=before_snapshot,
        after_snapshot=_case_audit_snapshot(case),
        is_sensitive=True,
    )
    db.commit()
    db.refresh(case)
    return _serialize_case(case)


def add_case_note(
    db: Session,
    *,
    case_id: str,
    payload: CaseNoteCreateRequest,
    actor_user_id: str,
    request: Request,
) -> CaseNoteResponse:
    case = _get_case(db, case_id=case_id)
    case_snapshot = _case_audit_snapshot(case)

    note = CaseNote(case_id=case.id, author_user_id=actor_user_id, **payload.model_dump())
    db.add(note)
    db.flush()
    record_case_event(
        db,
        case=case,
        action=CaseEventActionType.NOTE_ADDED.value,
        actor_user_id=actor_user_id,
        previous_status=case.status,
        new_status=case.status,
        note=payload.note_text,
        event_metadata={"note_id": note.id, "is_internal": payload.is_internal},
    )
    record_audit_event(
        db,
        action="case.note_added",
        entity_type="case",
        entity_id=case.id,
        actor_user_id=actor_user_id,
        request=request,
        metadata={"note_id": note.id, "is_internal": payload.is_internal},
        before_snapshot=case_snapshot,
        after_snapshot=case_snapshot,
        is_sensitive=True,
    )
    db.commit()
    db.refresh(note)
    return _serialize_case_note(note)


def attach_related_transactions(
    db: Session,
    *,
    case_id: str,
    payload: CaseTransactionAttachRequest,
    actor_user_id: str,
    request: Request,
) -> CaseDetailResponse:
    case = _get_case(db, case_id=case_id)
    before_snapshot = _case_audit_snapshot(case)
    transactions = _resolve_transactions(db, payload.transaction_ids)
    attached_transaction_ids = _attach_transactions_to_case(
        db,
        case=case,
        transactions=transactions,
        actor_user_id=actor_user_id,
        note=payload.note,
    )
    record_audit_event(
        db,
        action="case.transactions_attached",
        entity_type="case",
        entity_id=case.id,
        actor_user_id=actor_user_id,
        request=request,
        metadata={"transaction_ids": attached_transaction_ids},
        before_snapshot=before_snapshot,
        after_snapshot=_case_audit_snapshot(case),
        is_sensitive=True,
    )
    db.commit()
    db.expire_all()
    return get_case_detail(db, case_id=case.id)
