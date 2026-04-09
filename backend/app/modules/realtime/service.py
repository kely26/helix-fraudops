from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.alerts.models import Alert, AlertStatus
from app.modules.realtime.schemas import (
    LiveAlertStreamAlert,
    LiveAlertStreamSnapshot,
    LiveAlertStreamSummary,
)

OPEN_STATUSES = {
    AlertStatus.OPEN.value,
    AlertStatus.UNDER_REVIEW.value,
    AlertStatus.ESCALATED.value,
}


def _serialize_live_alert(alert: Alert) -> LiveAlertStreamAlert:
    return LiveAlertStreamAlert(
        id=alert.id,
        title=alert.title,
        severity=alert.severity,
        status=alert.status,
        score=float(alert.score),
        rule_code=alert.rule_code,
        detected_at=alert.detected_at,
        account_id=alert.account_id,
        customer_id=alert.customer_id,
        transaction_id=alert.transaction_id,
        assigned_to_user_id=alert.assigned_to_user_id,
    )


def get_live_alert_stream_snapshot(db: Session, *, recent_limit: int = 8) -> LiveAlertStreamSnapshot:
    recent_alerts = db.scalars(
        select(Alert)
        .order_by(Alert.detected_at.desc(), Alert.created_at.desc())
        .limit(recent_limit)
    ).all()
    open_summary_rows = db.execute(
        select(Alert.status, func.count(Alert.id))
        .where(Alert.status.in_(OPEN_STATUSES))
        .group_by(Alert.status)
    ).all()
    total_open = sum(int(count) for _, count in open_summary_rows)
    escalated_count = next(
        (int(count) for status, count in open_summary_rows if status == AlertStatus.ESCALATED.value),
        0,
    )
    critical_open_count = (
        db.scalar(
            select(func.count(Alert.id)).where(
                Alert.status.in_(OPEN_STATUSES),
                Alert.severity == "critical",
            )
        )
        or 0
    )
    unassigned_count = (
        db.scalar(
            select(func.count(Alert.id)).where(
                Alert.status.in_(OPEN_STATUSES),
                Alert.assigned_to_user_id.is_(None),
            )
        )
        or 0
    )
    return LiveAlertStreamSnapshot(
        generated_at=datetime.now(timezone.utc),
        summary=LiveAlertStreamSummary(
            total_open=int(total_open),
            escalated_count=int(escalated_count),
            critical_open_count=int(critical_open_count),
            unassigned_count=int(unassigned_count),
        ),
        recent_alerts=[_serialize_live_alert(alert) for alert in recent_alerts],
    )
