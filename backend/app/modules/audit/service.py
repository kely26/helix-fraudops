import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from fastapi import Request
from sqlalchemy import Select, asc, desc, func, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.logging import request_id_context
from app.core.pagination import Page, PageParams, build_page
from app.modules.audit.models import AuditLog
from app.modules.audit.schemas import AuditLogResponse

SENSITIVE_FIELD_MARKERS = {
    "password",
    "hashed_password",
    "access_token",
    "refresh_token",
    "token",
    "secret",
    "authorization",
    "credential",
    "credentials",
    "jti",
    "session_id",
}
AUDIT_SORT_FIELDS = {
    "occurred_at": AuditLog.occurred_at,
    "created_at": AuditLog.created_at,
    "action": AuditLog.action,
    "entity_type": AuditLog.entity_type,
    "outcome": AuditLog.outcome,
}


def _is_sensitive_key(key: str) -> bool:
    normalized = key.lower().replace("-", "_")
    return any(marker in normalized for marker in SENSITIVE_FIELD_MARKERS)


def _sanitize_value(value: Any, *, key: str | None = None, depth: int = 0) -> Any:
    if key and _is_sensitive_key(key):
        return "[REDACTED]"
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if depth >= 4:
        return "[TRUNCATED]"
    if isinstance(value, dict):
        sanitized: dict[str, Any] = {}
        for index, (item_key, item_value) in enumerate(value.items()):
            if index >= 50:
                sanitized["__truncated__"] = True
                break
            key_str = str(item_key)
            sanitized[key_str] = _sanitize_value(item_value, key=key_str, depth=depth + 1)
        return sanitized
    if isinstance(value, (list, tuple, set)):
        sanitized_items = []
        for index, item in enumerate(value):
            if index >= 50:
                sanitized_items.append("[TRUNCATED]")
                break
            sanitized_items.append(_sanitize_value(item, depth=depth + 1))
        return sanitized_items
    return str(value)


def sanitize_audit_payload(payload: dict[str, Any] | None) -> dict[str, Any] | None:
    if payload is None:
        return None
    return _sanitize_value(payload)


def _resolve_client_ip(request: Request | None) -> str | None:
    if request is None:
        return None
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    real_ip = request.headers.get("x-real-ip")
    if real_ip:
        return real_ip.strip()
    return request.client.host if request.client else None


def _build_integrity_hash_payload(audit_log: AuditLog) -> dict[str, Any]:
    return {
        "actor_user_id": audit_log.actor_user_id,
        "action": audit_log.action,
        "entity_type": audit_log.entity_type,
        "entity_id": audit_log.entity_id,
        "outcome": audit_log.outcome,
        "is_sensitive": audit_log.is_sensitive,
        "correlation_id": audit_log.correlation_id,
        "event_metadata": audit_log.event_metadata,
        "before_snapshot": audit_log.before_snapshot,
        "after_snapshot": audit_log.after_snapshot,
        "ip_address": audit_log.ip_address,
        "user_agent": audit_log.user_agent,
        "occurred_at": audit_log.occurred_at.isoformat(),
        "previous_integrity_hash": audit_log.previous_integrity_hash,
    }


def _calculate_integrity_hash(audit_log: AuditLog) -> str:
    serialized = json.dumps(_build_integrity_hash_payload(audit_log), sort_keys=True, default=str)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _latest_integrity_hash(db: Session) -> str | None:
    statement = (
        select(AuditLog.integrity_hash)
        .order_by(AuditLog.occurred_at.desc(), AuditLog.created_at.desc(), AuditLog.id.desc())
        .limit(1)
    )
    return db.scalar(statement)


def _serialize_audit_log(record: AuditLog) -> AuditLogResponse:
    return AuditLogResponse(
        id=record.id,
        actor_user_id=record.actor_user_id,
        actor_email=record.actor.email if record.actor else None,
        action=record.action,
        entity_type=record.entity_type,
        entity_id=record.entity_id,
        outcome=record.outcome,
        is_sensitive=record.is_sensitive,
        event_metadata=record.event_metadata,
        before_snapshot=record.before_snapshot,
        after_snapshot=record.after_snapshot,
        ip_address=record.ip_address,
        user_agent=record.user_agent,
        correlation_id=record.correlation_id,
        previous_integrity_hash=record.previous_integrity_hash,
        integrity_hash=record.integrity_hash,
        occurred_at=record.occurred_at,
    )


def _build_sorted_query(base_query: Select[tuple[AuditLog]], params: PageParams) -> Select[tuple[AuditLog]]:
    sort_column = AUDIT_SORT_FIELDS.get(params.sort_by, AuditLog.occurred_at)
    order_expression = asc(sort_column) if params.sort_order == "asc" else desc(sort_column)
    return base_query.order_by(order_expression, AuditLog.id.desc())


def record_audit_event(
    db: Session,
    *,
    action: str,
    entity_type: str,
    entity_id: str | None,
    actor_user_id: str | None = None,
    metadata: dict[str, Any] | None = None,
    request: Request | None = None,
    outcome: str = "success",
    before_snapshot: dict[str, Any] | None = None,
    after_snapshot: dict[str, Any] | None = None,
    is_sensitive: bool = False,
    correlation_id: str | None = None,
) -> AuditLog | None:
    settings = get_settings()
    if not settings.audit_log_enabled:
        return None

    audit_log = AuditLog(
        actor_user_id=actor_user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        outcome=outcome,
        is_sensitive=is_sensitive,
        correlation_id=correlation_id
        or (request.headers.get("x-request-id") if request else None)
        or request_id_context.get(),
        event_metadata=sanitize_audit_payload(metadata) or {},
        before_snapshot=sanitize_audit_payload(before_snapshot),
        after_snapshot=sanitize_audit_payload(after_snapshot),
        ip_address=_resolve_client_ip(request),
        user_agent=request.headers.get("user-agent") if request else None,
        occurred_at=datetime.now(timezone.utc),
    )
    audit_log.previous_integrity_hash = _latest_integrity_hash(db)
    audit_log.integrity_hash = _calculate_integrity_hash(audit_log)
    db.add(audit_log)
    db.flush()
    return audit_log


def list_audit_logs(
    db: Session,
    *,
    params: PageParams,
    action: str | None = None,
    entity_type: str | None = None,
    entity_id: str | None = None,
    actor_user_id: str | None = None,
    outcome: str | None = None,
    correlation_id: str | None = None,
    is_sensitive: bool | None = None,
    occurred_from: datetime | None = None,
    occurred_to: datetime | None = None,
) -> Page[AuditLogResponse]:
    filters = []
    if action:
        filters.append(AuditLog.action == action)
    if entity_type:
        filters.append(AuditLog.entity_type == entity_type)
    if entity_id:
        filters.append(AuditLog.entity_id == entity_id)
    if actor_user_id:
        filters.append(AuditLog.actor_user_id == actor_user_id)
    if outcome:
        filters.append(AuditLog.outcome == outcome)
    if correlation_id:
        filters.append(AuditLog.correlation_id == correlation_id)
    if is_sensitive is not None:
        filters.append(AuditLog.is_sensitive == is_sensitive)
    if occurred_from:
        filters.append(AuditLog.occurred_at >= occurred_from)
    if occurred_to:
        filters.append(AuditLog.occurred_at <= occurred_to)

    base_query = select(AuditLog).options(selectinload(AuditLog.actor)).where(*filters)
    query = _build_sorted_query(base_query, params)
    records = db.scalars(query.offset(params.offset).limit(params.page_size)).all()
    total_items = db.scalar(select(func.count()).select_from(AuditLog).where(*filters)) or 0
    return build_page(
        items=[_serialize_audit_log(record) for record in records],
        total_items=total_items,
        params=params,
    )
