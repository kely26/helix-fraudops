from sqlalchemy import select

from app.core.config import get_settings
from app.modules.users.models import User, UserStatus


def test_login_returns_tokens(client):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "analyst@helix.example.com", "password": "ChangeMe123!"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["access_token"]
    assert payload["refresh_token"]
    assert payload["role"] == "fraud_analyst"
    assert "transactions.ingest" in payload["permissions"]


def test_me_returns_current_user(client):
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "viewer@helix.example.com", "password": "ChangeMe123!"},
    )
    token = login.json()["access_token"]

    response = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    assert response.json()["email"] == "viewer@helix.example.com"
    assert response.json()["roles"] == ["viewer"]
    assert "alerts.read" in response.json()["permissions"]


def test_refresh_rotates_token_pair(client):
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "analyst@helix.example.com", "password": "ChangeMe123!"},
    )

    refresh = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": login.json()["refresh_token"]},
    )

    assert refresh.status_code == 200
    assert refresh.json()["access_token"] != login.json()["access_token"]
    assert refresh.json()["refresh_token"] != login.json()["refresh_token"]


def test_failed_login_increments_failed_attempt_counter(client, db_session_factory):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "analyst@helix.example.com", "password": "wrong-password"},
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"

    with db_session_factory() as session:
        analyst = session.scalar(select(User).where(User.email == "analyst@helix.example.com"))
        assert analyst.failed_login_attempts == 1


def test_inactive_user_cannot_authenticate(client, db_session_factory):
    with db_session_factory() as session:
        viewer = session.scalar(select(User).where(User.email == "viewer@helix.example.com"))
        viewer.status = UserStatus.DISABLED.value
        session.commit()

    response = client.post(
        "/api/v1/auth/login",
        json={"email": "viewer@helix.example.com", "password": "ChangeMe123!"},
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"


def test_account_is_locked_after_repeated_failed_logins(client, db_session_factory):
    for _ in range(5):
        response = client.post(
            "/api/v1/auth/login",
            json={"email": "analyst@helix.example.com", "password": "wrong-password"},
        )
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "invalid_credentials"

    successful_login_response = client.post(
        "/api/v1/auth/login",
        json={"email": "analyst@helix.example.com", "password": "ChangeMe123!"},
    )

    assert successful_login_response.status_code == 401
    assert successful_login_response.json()["error"]["code"] == "invalid_credentials"

    with db_session_factory() as session:
        analyst = session.scalar(select(User).where(User.email == "analyst@helix.example.com"))
        assert analyst.locked_until is not None


def test_refresh_with_invalid_token_returns_generic_authentication_failure(client):
    response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": "invalid-token"},
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "authentication_failed"
    assert response.json()["error"]["message"] == "Authentication failed"


def test_login_rate_limit_returns_429_after_threshold(client, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "auth_rate_limit_requests", 2)
    monkeypatch.setattr(settings, "auth_rate_limit_window_seconds", 60)

    for _ in range(2):
        response = client.post(
            "/api/v1/auth/login",
            json={"email": "analyst@helix.example.com", "password": "wrong-password"},
        )
        assert response.status_code == 401

    throttled_response = client.post(
        "/api/v1/auth/login",
        json={"email": "analyst@helix.example.com", "password": "wrong-password"},
    )

    assert throttled_response.status_code == 429
    assert throttled_response.json()["error"]["code"] == "rate_limit_exceeded"
