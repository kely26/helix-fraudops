from sqlalchemy import select

from app.modules.cases.models import Case
from app.modules.notifications.models import (
    NotificationChannel,
    NotificationEvent,
    NotificationEventType,
    NotificationStatus,
)
from app.modules.notifications.service import (
    ALERT_ASSIGNMENT_TEMPLATE_KEY,
    CASE_ESCALATION_TEMPLATE_KEY,
    create_notification_event,
    dispatch_notification_event,
)
from app.modules.users.models import User, UserRole


def test_email_notification_dispatch_tracks_mock_provider_and_is_idempotent(db_session_factory):
    with db_session_factory() as session:
        event = create_notification_event(
            session,
            event_type=NotificationEventType.ALERT_ASSIGNED.value,
            channel=NotificationChannel.EMAIL.value,
            destination="analyst@helix.example.com",
            template_key=ALERT_ASSIGNMENT_TEMPLATE_KEY,
            subject="Alert assigned: Suspicious transfer",
            payload={
                "alert_id": "alert-001",
                "alert_title": "Suspicious transfer",
                "severity": "high",
                "status": "open",
                "rule_code": "rapid_repeated_transfers",
            },
        )
        event_id = event.id
        session.commit()

    with db_session_factory() as session:
        first_dispatch = dispatch_notification_event(session, notification_event_id=event_id)
        session.commit()
        assert first_dispatch is not None
        assert first_dispatch.status == NotificationStatus.DELIVERED.value
        assert first_dispatch.provider_key == "mock_email"
        assert first_dispatch.provider_message_id.startswith("mock-email-")
        assert "You have been assigned alert" in (first_dispatch.rendered_body or "")
        first_attempt_count = first_dispatch.attempt_count
        first_provider_message_id = first_dispatch.provider_message_id

    with db_session_factory() as session:
        second_dispatch = dispatch_notification_event(session, notification_event_id=event_id)
        session.commit()
        assert second_dispatch is not None
        assert second_dispatch.status == NotificationStatus.DELIVERED.value
        assert second_dispatch.attempt_count == first_attempt_count
        assert second_dispatch.provider_message_id == first_provider_message_id


def test_invalid_sms_destination_fails_without_retry(db_session_factory):
    with db_session_factory() as session:
        event = create_notification_event(
            session,
            event_type=NotificationEventType.CASE_ESCALATED.value,
            channel=NotificationChannel.SMS.value,
            destination="0700000001",
            template_key=CASE_ESCALATION_TEMPLATE_KEY,
            payload={
                "case_id": "case-001",
                "case_number": "CASE-001",
                "case_title": "Escalated wallet investigation",
                "previous_status": "active",
                "status": "pending_external_info",
                "priority": "high",
                "resolution_summary": "Resolution notes: Waiting on telecom confirmation.",
            },
        )
        event_id = event.id
        session.commit()

    with db_session_factory() as session:
        dispatched = dispatch_notification_event(session, notification_event_id=event_id)
        session.commit()
        assert dispatched is not None
        assert dispatched.status == NotificationStatus.FAILED.value
        assert dispatched.attempt_count == 1
        assert "E.164" in (dispatched.last_error or "")


def test_case_escalation_status_change_creates_notifications(client, auth_headers, db_session_factory):
    with db_session_factory() as session:
        analyst = session.scalar(select(User).where(User.role == UserRole.FRAUD_ANALYST.value))
        investigator = session.scalar(select(User).where(User.role == UserRole.INVESTIGATOR.value))
        case = Case(
            case_number="CASE-NOTIFY-001",
            title="Cross-border cash-out review",
            summary="Investigate potential high-risk cross-border cash-out activity.",
            priority="high",
            status="active",
            assigned_to_user_id=investigator.id,
            opened_by_user_id=analyst.id,
        )
        session.add(case)
        session.commit()
        case_id = case.id

    response = client.post(
        f"/api/v1/cases/{case_id}/status",
        json={
            "status": "pending_external_info",
            "resolution_notes": "Waiting for telecom SIM swap verification.",
            "note": "Escalating for external dependency follow-up.",
        },
        headers=auth_headers,
    )

    assert response.status_code == 200
    with db_session_factory() as session:
        notifications = session.scalars(
            select(NotificationEvent)
            .where(
                NotificationEvent.case_id == case_id,
                NotificationEvent.event_type == NotificationEventType.CASE_ESCALATED.value,
            )
            .order_by(NotificationEvent.created_at.asc())
        ).all()
        assert len(notifications) >= 2
        assert all(event.status == NotificationStatus.DELIVERED.value for event in notifications)
        assert all(event.template_key == CASE_ESCALATION_TEMPLATE_KEY for event in notifications)
