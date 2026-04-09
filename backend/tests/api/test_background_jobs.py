from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from app.modules.alerts.models import Alert
from app.modules.cases.models import Case
from app.modules.fraud.models import RiskScore
from app.modules.notifications.models import NotificationEvent, NotificationEventType, NotificationStatus
from app.modules.transactions.models import Transaction
from app.modules.users.models import User, UserRole
from app.worker.tasks import send_stale_case_reminders_task
from tests.api.test_alerts import _create_open_alert


def test_bulk_transaction_assessment_endpoint_enqueues_and_evaluates_eagerly(
    client,
    auth_headers,
    db_session_factory,
):
    with db_session_factory() as session:
        transactions = session.scalars(
            select(Transaction).where(Transaction.external_transaction_id.in_(["TX-0001", "TX-0002"]))
        ).all()
        transaction_ids = [transaction.id for transaction in transactions]
        baseline_count = session.scalar(
            select(func.count()).select_from(RiskScore).where(RiskScore.transaction_id.in_(transaction_ids))
        )

    response = client.post(
        "/api/v1/transactions/assess/bulk",
        json={"transaction_ids": transaction_ids},
        headers=auth_headers,
    )

    assert response.status_code == 202
    payload = response.json()
    assert payload["transaction_count"] == 2
    assert payload["job"]["task_name"] == "transactions.evaluate_bulk"

    with db_session_factory() as session:
        updated_count = session.scalar(
            select(func.count()).select_from(RiskScore).where(RiskScore.transaction_id.in_(transaction_ids))
        )
    assert updated_count == baseline_count + 2


def test_alert_assignment_dispatches_notification_event(client, auth_headers, db_session_factory):
    with db_session_factory() as session:
        alert = _create_open_alert(session)
        investigator = session.scalar(select(User).where(User.role == UserRole.INVESTIGATOR.value))
        investigator_email = investigator.email

    response = client.post(
        f"/api/v1/alerts/{alert.id}/assign",
        json={"assigned_to_user_id": investigator.id, "note": "Assigning for queue handoff."},
        headers=auth_headers,
    )

    assert response.status_code == 200
    with db_session_factory() as session:
        notification = session.scalar(
            select(NotificationEvent)
            .where(
                NotificationEvent.alert_id == alert.id,
                NotificationEvent.event_type == NotificationEventType.ALERT_ASSIGNED.value,
            )
            .order_by(NotificationEvent.created_at.desc())
        )
        assert notification is not None
        assert notification.status == NotificationStatus.DELIVERED.value
        assert notification.destination == investigator_email


def test_daily_report_generation_route_persists_completed_artifact(client, auth_headers):
    generated_for_date = (datetime.now(timezone.utc).date() - timedelta(days=1)).isoformat()
    response = client.post(
        "/api/v1/reports/daily/generate",
        json={"generated_for_date": generated_for_date, "provider": "MTN Mobile Money"},
        headers=auth_headers,
    )

    assert response.status_code == 202
    payload = response.json()
    assert payload["job"]["task_name"] == "reports.generate_daily"
    report_id = payload["report"]["id"]

    detail_response = client.get(f"/api/v1/reports/generated/{report_id}", headers=auth_headers)
    assert detail_response.status_code == 200
    detail_payload = detail_response.json()
    assert detail_payload["status"] == "completed"
    assert detail_payload["artifact_payload"]["summary"]["total_transactions_ingested"] >= 1
    assert detail_payload["provider"] == "MTN Mobile Money"


def test_stale_case_reminder_task_creates_and_dispatches_notification(db_session_factory):
    with db_session_factory() as session:
        investigator = session.scalar(select(User).where(User.role == UserRole.INVESTIGATOR.value))
        case = Case(
            case_number="CASE-STALE-001",
            title="Dormant wallet review",
            summary="Review dormant wallet behavior after long inactivity.",
            priority="medium",
            status="active",
            assigned_to_user_id=investigator.id,
            opened_by_user_id=investigator.id,
        )
        session.add(case)
        session.flush()
        case.updated_at = datetime.now(timezone.utc) - timedelta(hours=48)
        case_id = case.id
        session.commit()

    result = send_stale_case_reminders_task.apply()
    assert result.result["reminder_count"] >= 1

    with db_session_factory() as session:
        notification = session.scalar(
            select(NotificationEvent)
            .where(
                NotificationEvent.case_id == case_id,
                NotificationEvent.event_type == NotificationEventType.STALE_CASE_REMINDER.value,
            )
            .order_by(NotificationEvent.created_at.desc())
        )
        assert notification is not None
        assert notification.status == NotificationStatus.DELIVERED.value
