"""
Tests for user management endpoints.
"""

from fastapi.testclient import TestClient

from src.models.organization import Organization
from src.models.user import User


def test_list_users_empty(client: TestClient, auth_headers: dict):
    """Initially only the sample user exists."""
    response = client.get("/api/v1/users", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert isinstance(data["data"], list)
    assert data["meta"]["total"] >= 1


def test_create_user(client: TestClient, auth_headers: dict, sample_organization: Organization):
    """Creating a valid user should succeed."""
    response = client.post(
        "/api/v1/users",
        headers=auth_headers,
        json={
            "username": "newuser",
            "email": "newuser@example.com",
            "password": "SecurePass@123",
            "first_name": "New",
            "last_name": "User",
        },
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["success"] is True
    assert data["data"]["username"] == "newuser"
    assert data["data"]["email"] == "newuser@example.com"
    assert data["data"]["status"] == "active"


def test_create_user_duplicate_username(
    client: TestClient, auth_headers: dict, sample_user: User
):
    """Duplicate username should be rejected."""
    response = client.post(
        "/api/v1/users",
        headers=auth_headers,
        json={
            "username": sample_user.username,
            "email": "another@example.com",
            "password": "SecurePass@123",
            "first_name": "Another",
            "last_name": "User",
        },
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "DUPLICATE_RECORD"


def test_create_user_duplicate_email(
    client: TestClient, auth_headers: dict, sample_user: User
):
    """Duplicate email should be rejected."""
    response = client.post(
        "/api/v1/users",
        headers=auth_headers,
        json={
            "username": "uniqueuser",
            "email": sample_user.email,
            "password": "SecurePass@123",
            "first_name": "Another",
            "last_name": "User",
        },
    )
    assert response.status_code == 409


def test_create_user_short_password(
    client: TestClient, auth_headers: dict
):
    """Password shorter than 8 chars should fail validation."""
    response = client.post(
        "/api/v1/users",
        headers=auth_headers,
        json={
            "username": "shortpass",
            "email": "shortpass@example.com",
            "password": "123",
            "first_name": "Short",
            "last_name": "Pass",
        },
    )
    assert response.status_code == 422


def test_get_user_by_id(
    client: TestClient, auth_headers: dict, sample_user: User
):
    """Fetching a user by ID should work."""
    response = client.get(f"/api/v1/users/{sample_user.id}", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["data"]["id"] == sample_user.id


def test_get_user_not_found(client: TestClient, auth_headers: dict):
    """Non-existent user should return 404."""
    response = client.get(
        "/api/v1/users/00000000-0000-0000-0000-000000000000",
        headers=auth_headers,
    )
    assert response.status_code == 404


def test_update_user(
    client: TestClient, auth_headers: dict, sample_user: User
):
    """Updating a user should persist changes."""
    response = client.patch(
        f"/api/v1/users/{sample_user.id}",
        headers=auth_headers,
        json={"first_name": "Updated", "last_name": "Name"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["data"]["first_name"] == "Updated"
    assert data["data"]["last_name"] == "Name"


def test_deactivate_user(
    client: TestClient, auth_headers: dict, sample_organization: Organization
):
    """Deactivating a user should set status to inactive."""
    # Create a user to deactivate
    create = client.post(
        "/api/v1/users",
        headers=auth_headers,
        json={
            "username": "todeactivate",
            "email": "todeactivate@example.com",
            "password": "SecurePass@123",
            "first_name": "To",
            "last_name": "Deactivate",
        },
    )
    user_id = create.json()["data"]["id"]

    response = client.delete(f"/api/v1/users/{user_id}", headers=auth_headers)
    assert response.status_code == 200

    # Verify status
    check = client.get(f"/api/v1/users/{user_id}", headers=auth_headers)
    assert check.json()["data"]["status"] == "inactive"


def test_cannot_deactivate_self(
    client: TestClient, auth_headers: dict, sample_user: User
):
    """User should not be able to deactivate themselves."""
    response = client.delete(
        f"/api/v1/users/{sample_user.id}", headers=auth_headers
    )
    assert response.status_code == 422


def test_list_users_requires_permission(client: TestClient):
    """Unauthenticated request should be rejected."""
    response = client.get("/api/v1/users")
    assert response.status_code == 401
  
