from sqlalchemy import select

from app.modules.accounts.models import WalletAccount
from app.modules.fraud.models import RiskScore


def test_issue_realtime_token(client, auth_headers):
    response = client.post("/api/v1/auth/realtime-token", headers=auth_headers)

    assert response.status_code == 200
    payload = response.json()
    assert payload["token_type"] == "realtime"
    assert payload["access_token"]


def test_fraud_simulation_returns_explainable_assessment(client, auth_headers, db_session_factory):
    with db_session_factory() as session:
        accounts = session.scalars(
            select(WalletAccount).where(WalletAccount.last_device_id.is_not(None)).limit(2)
        ).all()

    response = client.post(
        "/api/v1/fraud/simulate",
        headers=auth_headers,
        json={
            "source_account_id": accounts[0].id,
            "destination_account_id": accounts[1].id,
            "amount": 2500000,
            "currency": "UGX",
            "channel": "mobile_app",
            "transaction_type": "p2p_transfer",
            "status": "completed",
            "device_id": "device-lab-unknown",
            "telecom_provider": accounts[0].provider,
            "geolocation": {"country_code": "KE", "city": "Nairobi"},
            "sim_swap_flag": True,
            "occurred_at": "2026-04-08T18:00:00Z",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["assessment"]["total_score"] >= 0
    assert payload["assessment"]["score_breakdown"]
    assert payload["device_risk_profile"]["matches_last_seen_device"] is False


def test_ring_analysis_returns_clusters(client, auth_headers):
    response = client.get(
        "/api/v1/fraud/ring-analysis?limit=20&min_risk_score=40",
        headers=auth_headers,
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["summary"]["connected_component_count"] >= 1
    assert payload["nodes"]
    assert payload["clusters"]


def test_transaction_risk_explanation_returns_history_and_breakdown(
    client,
    auth_headers,
    db_session_factory,
):
    with db_session_factory() as session:
        latest_score = session.scalar(
            select(RiskScore).where(RiskScore.transaction_id.is_not(None)).order_by(RiskScore.evaluated_at.desc())
        )

    response = client.get(
        f"/api/v1/fraud/transactions/{latest_score.transaction_id}/explanation",
        headers=auth_headers,
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["transaction_id"] == latest_score.transaction_id
    assert payload["latest_risk_score_id"] == latest_score.id
    assert payload["historical_scores"]
    assert payload["score_breakdown"]


def test_realtime_alert_websocket_streams_snapshot(client, auth_headers):
    token_response = client.post("/api/v1/auth/realtime-token", headers=auth_headers)
    access_token = token_response.json()["access_token"]

    with client.websocket_connect(
        "/api/v1/realtime/alerts/ws",
        subprotocols=["helix-live-alerts.v1", access_token],
    ) as websocket:
        payload = websocket.receive_json()

    assert payload["event"] == "alerts.snapshot"
    assert "summary" in payload["payload"]
