from datetime import datetime, timezone

from tests.fixtures.builders import build_legacy_transaction_ingest_payload, build_transaction_ingest_payload


def test_transaction_ingestion_creates_record_and_scores(client, auth_headers):
    accounts = client.get("/api/v1/accounts", headers=auth_headers).json()["items"]

    response = client.post(
        "/api/v1/transactions/ingest",
        headers=auth_headers,
        json=build_transaction_ingest_payload(
            source_account_id=accounts[0]["id"],
            destination_account_id=accounts[1]["id"],
            external_transaction_id="TX-TEST-001",
            amount="2500000.00",
            telecom_provider="MTN Mobile Money",
            timestamp=datetime.now(timezone.utc),
            location_country="TZ",
            location_city="Arusha",
            sim_swap_flag=True,
        ),
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["ingest_status"] == "created"
    assert payload["transaction"]["external_transaction_id"] == "TX-TEST-001"
    assert float(payload["transaction"]["risk_score"]) >= 0


def test_bulk_transaction_ingestion_reports_duplicates_and_failures(client, auth_headers):
    accounts = client.get("/api/v1/accounts", headers=auth_headers).json()["items"]
    timestamp = datetime.now(timezone.utc).isoformat()

    response = client.post(
        "/api/v1/transactions/ingest/bulk",
        headers={**auth_headers, "Idempotency-Key": "bulk-demo-001"},
        json={
            "transactions": [
                {
                    "external_transaction_id": "TX-BULK-001",
                    "transaction_type": "p2p_transfer",
                    "amount": "150000.00",
                    "sender": {"account_id": accounts[0]["id"]},
                    "receiver": {"account_id": accounts[1]["id"]},
                    "timestamp": timestamp,
                    "telecom_provider": "MTN Mobile Money",
                },
                {
                    "external_transaction_id": "TX-BULK-001",
                    "transaction_type": "p2p_transfer",
                    "amount": "150000.00",
                    "sender": {"account_id": accounts[0]["id"]},
                    "receiver": {"account_id": accounts[1]["id"]},
                    "timestamp": timestamp,
                    "telecom_provider": "MTN Mobile Money",
                },
                {
                    "external_transaction_id": "TX-BULK-002",
                    "transaction_type": "p2p_transfer",
                    "amount": "180000.00",
                    "sender": {"msisdn": "+256700009999"},
                    "receiver": {"account_id": accounts[1]["id"]},
                    "timestamp": timestamp,
                },
            ],
            "continue_on_error": True,
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["created_count"] == 1
    assert payload["duplicate_count"] == 1
    assert payload["failed_count"] == 1
    assert payload["results"][0]["ingest_status"] == "created"
    assert payload["results"][1]["ingest_status"] == "duplicate"
    assert payload["results"][2]["ingest_status"] == "failed"


def test_legacy_transaction_payload_is_normalized_and_ingested(client, auth_headers):
    accounts = client.get("/api/v1/accounts", headers=auth_headers).json()["items"]

    response = client.post(
        "/api/v1/transactions/ingest",
        headers=auth_headers,
        json=build_legacy_transaction_ingest_payload(
            source_account_id=accounts[0]["id"],
            destination_account_id=accounts[1]["id"],
            external_transaction_id="TX-LEGACY-001",
            amount="980000.00",
            provider="Airtel Money",
            occurred_at=datetime.now(timezone.utc),
        ),
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["transaction"]["external_transaction_id"] == "TX-LEGACY-001"
    assert payload["transaction"]["telecom_provider"] == "Airtel Money"
    assert payload["transaction"]["location_country"] == "KE"
