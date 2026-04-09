from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.modules.alerts.models import Alert
from tests.fixtures.builders import build_transaction_ingest_payload


def test_api_workflow_from_ingestion_to_case_creation(client, auth_headers, db_session_factory):
    accounts_response = client.get("/api/v1/accounts", headers=auth_headers)
    assert accounts_response.status_code == 200
    accounts = accounts_response.json()["items"]

    transaction_payload = None
    base_timestamp = datetime.now(timezone.utc)
    for index in range(3):
        ingest_response = client.post(
            "/api/v1/transactions/ingest",
            headers=auth_headers,
            json=build_transaction_ingest_payload(
                source_account_id=accounts[0]["id"],
                destination_account_id=accounts[1]["id"],
                external_transaction_id=f"TX-INTEGRATION-00{index + 1}",
                amount="1200000.00",
                telecom_provider="MTN Mobile Money",
                timestamp=base_timestamp.replace(microsecond=0),
                location_country="KE",
                location_city="Nairobi",
                sim_swap_flag=True,
            ),
        )
        assert ingest_response.status_code == 201
        transaction_payload = ingest_response.json()["transaction"]
        base_timestamp = base_timestamp + timedelta(minutes=1)

    with db_session_factory() as session:
        alert = session.scalar(
            select(Alert).where(Alert.transaction_id == transaction_payload["id"])
        )
        assert alert is not None
        alert_id = alert.id

    case_create_response = client.post(
        f"/api/v1/cases/from-alerts/{alert_id}",
        headers=auth_headers,
        json={
            "summary": "Escalated after ingestion-driven fraud evaluation triggered an alert.",
        },
    )
    assert case_create_response.status_code == 201
    case_id = case_create_response.json()["id"]

    case_summary_response = client.get(
        f"/api/v1/cases/{case_id}/summary",
        headers=auth_headers,
    )
    assert case_summary_response.status_code == 200
    summary_payload = case_summary_response.json()
    assert summary_payload["alert_count"] == 1
    assert summary_payload["related_transaction_count"] >= 1
    assert summary_payload["status"] in {"new", "active"}
