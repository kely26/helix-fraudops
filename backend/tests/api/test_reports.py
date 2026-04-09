from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.modules.accounts.models import WalletAccount
from app.modules.cases.models import Case
from app.modules.devices.models import Device, DeviceTrustLevel
from app.modules.transactions.models import Transaction
from app.modules.users.models import User, UserRole
from tests.api.test_alerts import _create_open_alert


def test_dashboard_reports_return_dashboard_ready_analytics(client, auth_headers, db_session_factory):
    now = datetime.now(timezone.utc)
    with db_session_factory() as session:
        transactions = session.scalars(select(Transaction).order_by(Transaction.external_transaction_id.asc())).all()
        channel_map = {
            "TX-0001": "ussd",
            "TX-0002": "ussd",
            "TX-0003": "mobile_app",
            "TX-0004": "agent_pos",
            "TX-0005": "mobile_app",
        }
        for transaction in transactions:
            if transaction.external_transaction_id in channel_map:
                transaction.channel = channel_map[transaction.external_transaction_id]

        sarah_account = session.scalar(
            select(WalletAccount).where(WalletAccount.account_number_masked == "2567****0101")
        )
        john_account = session.scalar(
            select(WalletAccount).where(WalletAccount.account_number_masked == "2567****0104")
        )
        session.add_all(
            [
                Device(
                    owner_customer_id=sarah_account.customer_id,
                    last_used_account_id=sarah_account.id,
                    device_fingerprint="device-001",
                    device_type="android_phone",
                    trust_level=DeviceTrustLevel.SUSPICIOUS.value,
                    trust_score=82.0,
                    first_seen_at=now - timedelta(days=5),
                    last_seen_at=now - timedelta(minutes=5),
                ),
                Device(
                    owner_customer_id=john_account.customer_id,
                    last_used_account_id=john_account.id,
                    device_fingerprint="device-104",
                    device_type="android_phone",
                    trust_level=DeviceTrustLevel.COMPROMISED.value,
                    trust_score=96.0,
                    first_seen_at=now - timedelta(days=10),
                    last_seen_at=now - timedelta(minutes=15),
                ),
            ]
        )

        alert = _create_open_alert(session)
        alerted_transaction = session.scalar(select(Transaction).where(Transaction.id == alert.transaction_id))
        alerted_transaction.occurred_at = now - timedelta(minutes=50)
        alert.detected_at = now - timedelta(minutes=45)
        session.commit()

        investigator = session.scalar(select(User).where(User.role == UserRole.INVESTIGATOR.value))

    assign_response = client.post(
        f"/api/v1/alerts/{alert.id}/assign",
        json={"assigned_to_user_id": investigator.id, "note": "Analyst picked up this alert promptly."},
        headers=auth_headers,
    )
    assert assign_response.status_code == 200

    case_response = client.post(
        f"/api/v1/cases/from-alerts/{alert.id}",
        json={
            "assigned_to_user_id": investigator.id,
            "summary": "Escalated for deeper review after cross-border anomaly correlation.",
        },
        headers=auth_headers,
    )
    assert case_response.status_code == 201
    case_id = case_response.json()["id"]

    with db_session_factory() as session:
        case = session.scalar(select(Case).where(Case.id == case_id))
        case.created_at = now - timedelta(hours=6)
        session.commit()

    close_case_response = client.post(
        f"/api/v1/cases/{case_id}/status",
        json={
            "status": "closed",
            "resolution_notes": "Case resolved after preventative controls blocked the withdrawal.",
            "note": "Closing the case after final verification.",
        },
        headers=auth_headers,
    )
    assert close_case_response.status_code == 200

    close_alert_response = client.post(
        f"/api/v1/alerts/{alert.id}/close",
        json={
            "resolution_status": "confirmed_fraud",
            "resolution_reason": "Confirmed account takeover, outgoing transaction blocked.",
        },
        headers=auth_headers,
    )
    assert close_alert_response.status_code == 200

    dashboard_response = client.get(
        "/api/v1/reports/dashboard",
        params={"date_from": (now - timedelta(days=7)).isoformat(), "top_n": 3},
        headers=auth_headers,
    )
    assert dashboard_response.status_code == 200
    payload = dashboard_response.json()

    assert payload["summary"]["total_transactions_ingested"] >= 6
    assert payload["alerts_by_severity"]
    assert payload["alerts_by_status"]
    assert payload["fraud_trend"]
    assert payload["top_risky_wallets"]
    assert payload["top_risky_devices"]
    assert payload["average_analyst_response_time"]["measured_alerts"] >= 1
    assert payload["average_analyst_response_time"]["average_minutes"] is not None
    assert payload["fraud_loss_prevented_estimate"]["is_placeholder"] is True
    assert payload["fraud_loss_prevented_estimate"]["estimated_amount"] > 0
    assert payload["daily_transaction_heatmap"]
    assert payload["case_resolution_statistics"]["closed_cases"] >= 1


def test_reports_support_provider_and_channel_filters(client, auth_headers):
    dashboard_response = client.get(
        "/api/v1/reports/dashboard",
        params={"provider": "Airtel Money", "channel": "mobile_app"},
        headers=auth_headers,
    )
    assert dashboard_response.status_code == 200
    payload = dashboard_response.json()
    assert payload["filters"]["provider"] == "Airtel Money"
    assert payload["filters"]["channel"] == "mobile_app"
    assert payload["summary"]["total_transactions_ingested"] >= 2
    assert payload["top_risky_wallets"][0]["provider"] == "Airtel Money"

    trend_response = client.get(
        "/api/v1/reports/dashboard/trend",
        params={"provider": "Airtel Money", "channel": "mobile_app"},
        headers=auth_headers,
    )
    assert trend_response.status_code == 200
    assert isinstance(trend_response.json()["points"], list)

    heatmap_response = client.get(
        "/api/v1/reports/dashboard/heatmap",
        params={"provider": "Airtel Money", "channel": "mobile_app"},
        headers=auth_headers,
    )
    assert heatmap_response.status_code == 200
    cells = heatmap_response.json()["cells"]
    assert len(cells) >= 1
    assert sum(cell["transaction_count"] for cell in cells) == payload["summary"]["total_transactions_ingested"]

    overview_response = client.get(
        "/api/v1/reports/overview",
        params={"provider": "Airtel Money", "channel": "mobile_app"},
        headers=auth_headers,
    )
    assert overview_response.status_code == 200
    assert overview_response.json()["metrics"][0]["value"] == float(
        payload["summary"]["total_transactions_ingested"]
    )
