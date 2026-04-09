from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import select

from app.modules.accounts.models import WalletAccount
from app.modules.alerts.models import Alert
from app.modules.cases.models import CaseStatus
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
                external_transaction_id=f"TX-CASE-{suffix}-{index}",
                transaction_type=TransactionType.P2P_TRANSFER.value,
                amount=Decimal("1200000.00"),
                fee_amount=Decimal("500.00"),
                source_account_id=source_account.id,
                destination_account_id=destination_account.id,
                initiated_by_customer_id=customer.id,
                beneficiary_customer_id=beneficiary.id,
                device_id=f"device-case-{suffix}-{index}",
                location_country="KE",
                location_city="Nairobi",
                occurred_at=now + timedelta(minutes=index),
                sim_swap_flag=True,
            )
        )
    session.commit()

    transaction = session.scalar(
        select(Transaction).where(Transaction.external_transaction_id == f"TX-CASE-{suffix}-2")
    )
    assessment = evaluate_transaction(session, transaction.id)
    session.commit()
    return session.scalar(select(Alert).where(Alert.id == assessment.alert_id))


def test_create_case_from_alert_builds_summary_and_links_primary_transaction(
    client,
    auth_headers,
    db_session_factory,
):
    with db_session_factory() as session:
        alert = _create_open_alert(session)
        investigator = session.scalar(select(User).where(User.role == UserRole.INVESTIGATOR.value))

    response = client.post(
        f"/api/v1/cases/from-alerts/{alert.id}",
        json={
            "assigned_to_user_id": investigator.id,
            "summary": "Investigate account takeover signals for this alert.",
        },
        headers=auth_headers,
    )
    assert response.status_code == 201
    case_payload = response.json()
    assert case_payload["status"] == CaseStatus.ACTIVE.value
    assert case_payload["assigned_to_user_id"] == investigator.id

    summary_response = client.get(
        f"/api/v1/cases/{case_payload['id']}/summary",
        headers=auth_headers,
    )
    assert summary_response.status_code == 200
    summary_payload = summary_response.json()
    assert summary_payload["alert_count"] == 1
    assert summary_payload["related_transaction_count"] >= 1

    detail_response = client.get(f"/api/v1/cases/{case_payload['id']}", headers=auth_headers)
    assert detail_response.status_code == 200
    detail_payload = detail_response.json()
    assert len(detail_payload["alerts"]) == 1
    assert len(detail_payload["related_transactions"]) >= 1
    assert any(event["action"] == "created_from_alert" for event in detail_payload["timeline"])


def test_case_assignment_notes_transactions_status_and_search(
    client,
    auth_headers,
    db_session_factory,
):
    with db_session_factory() as session:
        investigator = session.scalar(select(User).where(User.role == UserRole.INVESTIGATOR.value))
        tx4 = session.scalar(select(Transaction).where(Transaction.external_transaction_id == "TX-0004"))
        tx5 = session.scalar(select(Transaction).where(Transaction.external_transaction_id == "TX-0005"))

    create_response = client.post(
        "/api/v1/cases",
        json={
            "title": "Merchant payout investigation",
            "summary": "Review linked merchant payouts and beneficiary concentration indicators.",
            "priority": "high",
        },
        headers=auth_headers,
    )
    assert create_response.status_code == 201
    case_id = create_response.json()["id"]

    assign_response = client.post(
        f"/api/v1/cases/{case_id}/assign",
        json={"assigned_to_user_id": investigator.id, "note": "Assigning to investigations team."},
        headers=auth_headers,
    )
    assert assign_response.status_code == 200
    assert assign_response.json()["status"] == CaseStatus.ACTIVE.value

    note_response = client.post(
        f"/api/v1/cases/{case_id}/notes",
        json={"note_text": "Requested provider-side trace for beneficiary activity.", "is_internal": True},
        headers=auth_headers,
    )
    assert note_response.status_code == 201

    attach_response = client.post(
        f"/api/v1/cases/{case_id}/transactions",
        json={"transaction_ids": [tx4.id, tx5.id], "note": "Linked related cash-out activity."},
        headers=auth_headers,
    )
    assert attach_response.status_code == 200
    attach_payload = attach_response.json()
    assert len(attach_payload["related_transactions"]) == 2

    status_response = client.post(
        f"/api/v1/cases/{case_id}/status",
        json={
            "status": CaseStatus.PENDING_EXTERNAL_INFO.value,
            "note": "Waiting on external telecom data.",
        },
        headers=auth_headers,
    )
    assert status_response.status_code == 200
    assert status_response.json()["status"] == CaseStatus.PENDING_EXTERNAL_INFO.value

    search_response = client.get(
        "/api/v1/cases",
        params={"q": "Merchant payout", "status": CaseStatus.PENDING_EXTERNAL_INFO.value},
        headers=auth_headers,
    )
    assert search_response.status_code == 200
    items = search_response.json()["items"]
    assert any(item["id"] == case_id for item in items)

    timeline_response = client.get(f"/api/v1/cases/{case_id}/timeline", headers=auth_headers)
    assert timeline_response.status_code == 200
    actions = [event["action"] for event in timeline_response.json()]
    assert "assigned" in actions
    assert "note_added" in actions
    assert "transactions_attached" in actions
    assert "status_changed" in actions
