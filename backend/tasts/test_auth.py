"""
Tests for authentication endpoints.
"""

from fastapi.testclient import TestClient

from src.models.user import User


def test_health_check(client: TestClient):
    """Health endpoint should return healthy status."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["status"] == "healthy"


def test_root_endpoint(client: TestClient):
    """Root endpoint should return app info."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "name" in data["data"]


def test_login_success(client: TestClient, sample_user: User):
    """Valid credentials should return tokens."""
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": sample_user.email,
            "password": "Test@1234",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "access_token" in data["data"]
    assert "refresh_token" in data["data"]
    assert data["data"]["token_type"] == "Bearer"
    assert data["data"]["user"]["email"] == sample_user.email


def test_login_wrong_password(client: TestClient, sample_user: User):
    """Wrong password should be rejected."""
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": sample_user.email,
            "password": "WrongPassword",
        },
    )
    assert response.status_code == 401
    data = response.json()
    assert data["success"] is False
    assert data["error"]["code"] == "INVALID_CREDENTIALS"


def test_login_unknown_email(client: TestClient):
    """Unknown email should be rejected."""
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "nobody@example.com",
            "password": "whatever",
        },
    )
    assert response.status_code == 401
    data = response.json()
    assert data["success"] is False


def test_login_invalid_email_format(client: TestClient):
    """Invalid email format should fail validation."""
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "not-an-email",
            "password": "whatever",
        },
    )
    assert response.status_code == 422


def test_get_current_user(client: TestClient, auth_headers: dict, sample_user: User):
    """Authenticated user should be able to fetch their info."""
    response = client.get("/api/v1/auth/me", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["email"] == sample_user.email
    assert data["data"]["is_superuser"] is True


def test_get_current_user_without_token(client: TestClient):
    """Request without token should be rejected."""
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_get_current_user_with_invalid_token(client: TestClient):
    """Invalid token should be rejected."""
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid-token"},
    )
    assert response.status_code == 401


def test_refresh_token(client: TestClient, sample_user: User):
    """Refresh token should generate new tokens."""
    login = client.post(
        "/api/v1/auth/login",
        json={"email": sample_user.email, "password": "Test@1234"},
    )
    refresh_token = login.json()["data"]["refresh_token"]

    response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data["data"]
    assert "refresh_token" in data["data"]


def test_refresh_with_invalid_token(client: TestClient):
    """Invalid refresh token should be rejected."""
    response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": "invalid-refresh-token"},
    )
    assert response.status_code == 401


def test_logout(client: TestClient, auth_headers: dict):
    """Logout should succeed for authenticated user."""
    response = client.post("/api/v1/auth/logout", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["success"] is True


def test_change_password_success(
    client: TestClient, auth_headers: dict, sample_user: User
):
    """Change password with correct current password should succeed."""
    response = client.post(
        "/api/v1/auth/change-password",
        headers=auth_headers,
        json={
            "current_password": "Test@1234",
            "new_password": "NewTest@5678",
        },
    )
    assert response.status_code == 200

    # Verify login with new password
    login = client.post(
        "/api/v1/auth/login",
        json={"email": sample_user.email, "password": "NewTest@5678"},
    )
    assert login.status_code == 200


def test_change_password_wrong_current(
    client: TestClient, auth_headers: dict
):
    """Wrong current password should be rejected."""
    response = client.post(
        "/api/v1/auth/change-password",
        headers=auth_headers,
        json={
            "current_password": "WrongPassword",
            "new_password": "NewTest@5678",
        },
    )
    assert response.status_code == 401


def test_change_password_too_short(
    client: TestClient, auth_headers: dict
):
    """New password shorter than 8 chars should fail validation."""
    response = client.post(
        "/api/v1/auth/change-password",
        headers=auth_headers,
        json={
            "current_password": "Test@1234",
            "new_password": "short",
        },
    )
    assert response.status_code == 422
  
