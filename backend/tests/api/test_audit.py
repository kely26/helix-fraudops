from sqlalchemy import select

from app.modules.fraud.models import FraudRule
from app.modules.users.models import User, UserRole
from tests.api.test_alerts import _create_open_alert


def _login_headers(client, *, email: str, password: str = "ChangeMe123!") -> dict[str, str]:
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_admin_can_query_failed_login_audit_with_snapshots(client, db_session_factory):
    with db_session_factory() as session:
        viewer = session.scalar(select(User).where(User.role == UserRole.VIEWER.value))

    failed_login = client.post(
        "/api/v1/auth/login",
        json={"email": viewer.email, "password": "WrongPassword123!"},
    )
    assert failed_login.status_code == 401

    admin_headers = _login_headers(client, email="admin@helix.example.com")
    audit_response = client.get(
        "/api/v1/audit-logs",
        params={
            "action": "auth.login.failed",
            "entity_id": viewer.id,
            "outcome": "failure",
            "is_sensitive": "true",
        },
        headers=admin_headers,
    )

    assert audit_response.status_code == 200
    payload = audit_response.json()
    assert payload["total_items"] == 1
    item = payload["items"][0]
    assert item["actor_user_id"] == viewer.id
    assert item["entity_type"] == "user"
    assert item["before_snapshot"]["failed_login_attempts"] == 0
    assert item["after_snapshot"]["failed_login_attempts"] == 1
    assert item["is_sensitive"] is True
    assert item["integrity_hash"]


def test_alert_assignment_audit_entry_contains_before_after_state(client, auth_headers, db_session_factory):
    with db_session_factory() as session:
        alert = _create_open_alert(session)
        investigator = session.scalar(select(User).where(User.role == UserRole.INVESTIGATOR.value))

    assign_response = client.post(
        f"/api/v1/alerts/{alert.id}/assign",
        json={"assigned_to_user_id": investigator.id, "note": "Assigning for escalation review."},
        headers=auth_headers,
    )
    assert assign_response.status_code == 200

    admin_headers = _login_headers(client, email="admin@helix.example.com")
    audit_response = client.get(
        "/api/v1/audit-logs",
        params={"action": "alert.assigned", "entity_id": alert.id},
        headers=admin_headers,
    )

    assert audit_response.status_code == 200
    item = audit_response.json()["items"][0]
    assert item["before_snapshot"]["assigned_to_user_id"] is None
    assert item["after_snapshot"]["assigned_to_user_id"] == investigator.id
    assert item["before_snapshot"]["status"] == "open"
    assert item["after_snapshot"]["status"] == "under_review"
    assert item["previous_integrity_hash"] is not None


def test_admin_setting_and_rule_updates_are_queryable_sensitive_audit_events(client, db_session_factory):
    with db_session_factory() as session:
        _create_open_alert(session)
        fraud_rule = session.scalar(select(FraudRule).order_by(FraudRule.code.asc()))

    admin_headers = _login_headers(client, email="admin@helix.example.com")

    setting_response = client.put(
        "/api/v1/admin/settings/fraud.scoring",
        json={
            "value": {
                "weights": {"rules_weight": 0.65, "anomaly_weight": 0.35, "ml_weight": 0.0},
                "thresholds": {"medium_min": 45, "high_min": 70, "critical_min": 90, "alert_threshold": 75},
            },
            "description": "Adjusted thresholds for elevated fraud pressure.",
        },
        headers={**admin_headers, "x-request-id": "audit-admin-setting-001"},
    )
    assert setting_response.status_code == 200

    rule_response = client.put(
        f"/api/v1/admin/fraud-rules/{fraud_rule.id}",
        json={"threshold_value": "2500000.00", "weight": "2.25"},
        headers=admin_headers,
    )
    assert rule_response.status_code == 200
    assert rule_response.json()["version"] >= 2

    setting_audit = client.get(
        "/api/v1/audit-logs",
        params={"action": "admin.setting_updated", "correlation_id": "audit-admin-setting-001"},
        headers=admin_headers,
    )
    assert setting_audit.status_code == 200
    setting_item = setting_audit.json()["items"][0]
    assert setting_item["actor_email"] == "admin@helix.example.com"
    assert setting_item["is_sensitive"] is True
    assert setting_item["before_snapshot"]["key"] == "fraud.scoring"
    assert setting_item["after_snapshot"]["value"]["thresholds"]["alert_threshold"] == 75

    rule_audit = client.get(
        "/api/v1/audit-logs",
        params={"action": "fraud.rule_updated", "entity_id": fraud_rule.id},
        headers=admin_headers,
    )
    assert rule_audit.status_code == 200
    rule_item = rule_audit.json()["items"][0]
    assert rule_item["entity_type"] == "fraud_rule"
    assert rule_item["before_snapshot"]["version"] + 1 == rule_item["after_snapshot"]["version"]
    assert rule_item["after_snapshot"]["threshold_value"] == "2500000.00"
    assert rule_item["after_snapshot"]["weight"] == "2.25"
