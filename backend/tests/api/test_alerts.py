from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import select

from app.modules.accounts.models import WalletAccount
from app.modules.alerts.models import Alert, AlertActionType, AlertEvent, AlertStatus
from app.modules.customers.models import Customer
from app.modules.fraud.service import evaluate_transaction
from app.modules.transactions.models import Transaction, TransactionType
from app.modules.users.models import User, UserRole


def _create_open_alert(session) -> Alert:
    customer = session.scalar(select(Customer).where(Customer.external_customer_ref == "CUST-1001"))
    beneficiary = session.scalar(select(Customer).where(Customer.external_customer_ref == "CUST-1002"))
    source_account = session.scalar(select(WalletAccount).where(WalletAccount.customer_id == customer.id))
    destination_account = session.scalar(select(WalletAccount).where(WalletAccount.customer_id == beneficiary.id))

    suffix = uuid4().hex[:8]
    now = datetime.now(timezone.utc)
    for index in range(3):
        session.add(
            Transaction(
                external_transaction_id=f"TX-ALERT-{suffix}-{index}",
                transaction_type=TransactionType.P2P_TRANSFER.value,
                amount=Decimal("1200000.00"),
                fee_amount=Decimal("500.00"),
                source_account_id=source_account.id,
                destination_account_id=destination_account.id,
                initiated_by_customer_id=customer.id,
                beneficiary_customer_id=beneficiary.id,
                device_id=f"device-alert-{suffix}-{index}",
                location_country="KE",
                location_city="Nairobi",
                occurred_at=now + timedelta(minutes=index),
                sim_swap_flag=True,
            )
        )
    session.commit()

    transaction = session.scalar(
        select(Transaction).where(Transaction.external_transaction_id == f"TX-ALERT-{suffix}-2")
    )
    assessment = evaluate_transaction(session, transaction.id)
    session.commit()

    alert = session.scalar(select(Alert).where(Alert.id == assessment.alert_id))
    return alert


def test_system_creates_alert_with_initial_timeline(reset_database, db_session_factory):
    with db_session_factory() as session:
        alert = _create_open_alert(session)
        timeline = session.scalars(
            select(AlertEvent).where(AlertEvent.alert_id == alert.id).order_by(AlertEvent.occurred_at.asc())
        ).all()

        assert alert.status == AlertStatus.OPEN.value
        assert len(timeline) == 1
        assert timeline[0].action == AlertActionType.SYSTEM_CREATED.value


def test_list_alerts_supports_filtering_sorting_and_detail(client, auth_headers, db_session_factory):
    with db_session_factory() as session:
        alert = _create_open_alert(session)

    response = client.get(
        "/api/v1/alerts",
        params={"status": "open", "sort_by": "score", "sort_order": "desc", "page_size": 10},
        headers=auth_headers,
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["page"] == 1
    assert payload["page_size"] == 10
    assert any(item["id"] == alert.id for item in payload["items"])

    detail_response = client.get(f"/api/v1/alerts/{alert.id}", headers=auth_headers)
    assert detail_response.status_code == 200
    detail_payload = detail_response.json()
    assert detail_payload["id"] == alert.id
    assert detail_payload["timeline"][0]["action"] == AlertActionType.SYSTEM_CREATED.value


def test_assign_escalate_close_and_timeline(client, auth_headers, db_session_factory):
    with db_session_factory() as session:
        alert = _create_open_alert(session)
        investigator = session.scalar(select(User).where(User.role == UserRole.INVESTIGATOR.value))

    assign_response = client.post(
        f"/api/v1/alerts/{alert.id}/assign",
        json={
            "assigned_to_user_id": investigator.id,
            "note": "Taking ownership for analyst review.",
        },
        headers=auth_headers,
    )
    assert assign_response.status_code == 200
    assign_payload = assign_response.json()
    assert assign_payload["status"] == AlertStatus.UNDER_REVIEW.value
    assert assign_payload["assigned_to_user_id"] == investigator.id

    escalate_response = client.post(
        f"/api/v1/alerts/{alert.id}/escalate",
        json={"reason": "Escalating due to multi-signal compromise indicators."},
        headers=auth_headers,
    )
    assert escalate_response.status_code == 200
    escalate_payload = escalate_response.json()
    assert escalate_payload["status"] == AlertStatus.ESCALATED.value

    close_response = client.post(
        f"/api/v1/alerts/{alert.id}/close",
        json={
            "resolution_status": AlertStatus.CONFIRMED_FRAUD.value,
            "resolution_reason": "Account takeover confirmed after telecom validation.",
        },
        headers=auth_headers,
    )
    assert close_response.status_code == 200
    close_payload = close_response.json()
    assert close_payload["status"] == AlertStatus.CONFIRMED_FRAUD.value
    assert close_payload["resolution_reason"] == "Account takeover confirmed after telecom validation."
    assert close_payload["resolved_at"] is not None

    timeline_response = client.get(f"/api/v1/alerts/{alert.id}/timeline", headers=auth_headers)
    assert timeline_response.status_code == 200
    actions = [event["action"] for event in timeline_response.json()]
    assert actions[0] == AlertActionType.SYSTEM_CREATED.value
    assert AlertActionType.ASSIGNED.value in actions
    assert AlertActionType.ESCALATED.value in actions
    assert AlertActionType.CLOSED.value in actions
