def test_viewer_cannot_access_admin_users(client):
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "viewer@helix.example.com", "password": "ChangeMe123!"},
    )
    token = login.json()["access_token"]

    response = client.get("/api/v1/admin/users", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 403


def test_admin_can_access_admin_users(client):
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@helix.example.com", "password": "ChangeMe123!"},
    )
    token = login.json()["access_token"]

    response = client.get("/api/v1/admin/users", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    assert len(response.json()) >= 4


def test_viewer_fails_permission_guard_example(client):
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "viewer@helix.example.com", "password": "ChangeMe123!"},
    )
    token = login.json()["access_token"]

    response = client.get(
        "/api/v1/auth/examples/permission-guard",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403
