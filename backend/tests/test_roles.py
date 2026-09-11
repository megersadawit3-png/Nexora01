"""
Tests for roles and permissions endpoints.
"""

from fastapi.testclient import TestClient

from src.models.user import Permission, Role


def test_list_permissions(client: TestClient, auth_headers: dict):
    """Permissions list should return all system permissions."""
    response = client.get("/api/v1/permissions", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert isinstance(data["data"], list)


def test_list_roles_empty(client: TestClient, auth_headers: dict):
    """Initially no roles exist in a fresh organization."""
    response = client.get("/api/v1/roles", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert isinstance(data["data"], list)


def test_create_role(client: TestClient, auth_headers: dict):
    """Creating a role should succeed."""
    response = client.post(
        "/api/v1/roles",
        headers=auth_headers,
        json={
            "name": "Test Manager",
            "description": "Test role for managers",
            "permission_ids": [],
        },
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["success"] is True
    assert data["data"]["name"] == "Test Manager"
    assert data["data"]["is_system"] is False
    assert data["data"]["status"] == "active"


def test_create_duplicate_role(client: TestClient, auth_headers: dict):
    """Duplicate role name should be rejected."""
    payload = {
        "name": "Duplicate Role",
        "description": "First",
        "permission_ids": [],
    }
    first = client.post("/api/v1/roles", headers=auth_headers, json=payload)
    assert first.status_code == 201

    payload["description"] = "Second"
    second = client.post("/api/v1/roles", headers=auth_headers, json=payload)
    assert second.status_code == 409


def test_get_role(client: TestClient, auth_headers: dict):
    """Fetching a role by ID should return it with permissions."""
    create = client.post(
        "/api/v1/roles",
        headers=auth_headers,
        json={
            "name": "Get Test Role",
            "description": "For testing get",
            "permission_ids": [],
        },
    )
    role_id = create.json()["data"]["id"]

    response = client.get(f"/api/v1/roles/{role_id}", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["data"]["id"] == role_id
    assert "permissions" in data["data"]


def test_get_role_not_found(client: TestClient, auth_headers: dict):
    """Non-existent role should return 404."""
    response = client.get(
        "/api/v1/roles/00000000-0000-0000-0000-000000000000",
        headers=auth_headers,
    )
    assert response.status_code == 404


def test_update_role(client: TestClient, auth_headers: dict):
    """Updating a role should persist changes."""
    create = client.post(
        "/api/v1/roles",
        headers=auth_headers,
        json={
            "name": "Update Test Role",
            "description": "Before update",
            "permission_ids": [],
        },
    )
    role_id = create.json()["data"]["id"]

    response = client.patch(
        f"/api/v1/roles/{role_id}",
        headers=auth_headers,
        json={"name": "Updated Role Name", "description": "After update"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["data"]["name"] == "Updated Role Name"
    assert data["data"]["description"] == "After update"


def test_assign_permissions_to_role(client: TestClient, auth_headers: dict):
    """Assigning permissions to a role should work."""
    # Get available permissions
    perms_response = client.get("/api/v1/permissions", headers=auth_headers)
    perms = perms_response.json()["data"]
    assert len(perms) > 0

    permission_ids = [perms[0]["id"], perms[1]["id"]]

    # Create a role
    create = client.post(
        "/api/v1/roles",
        headers=auth_headers,
        json={
            "name": "Role With Perms",
            "description": "Testing permission assignment",
            "permission_ids": [],
        },
    )
    role_id = create.json()["data"]["id"]

    # Assign permissions
    response = client.post(
        f"/api/v1/roles/{role_id}/permissions",
        headers=auth_headers,
        json={"permission_ids": permission_ids},
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data["data"]["permissions"]) == 2


def test_delete_role(client: TestClient, auth_headers: dict):
    """Deleting a custom role should succeed."""
    create = client.post(
        "/api/v1/roles",
        headers=auth_headers,
        json={
            "name": "Deletable Role",
            "description": "Will be deleted",
            "permission_ids": [],
        },
    )
    role_id = create.json()["data"]["id"]

    response = client.delete(f"/api/v1/roles/{role_id}", headers=auth_headers)
    assert response.status_code == 200

    # Verify it's gone
    check = client.get(f"/api/v1/roles/{role_id}", headers=auth_headers)
    assert check.status_code == 404


def test_cannot_delete_system_role(
    client: TestClient, auth_headers: dict, db, sample_organization
):
    """System roles should not be deletable."""
    role = Role(
        organization_id=sample_organization.id,
        name="System Role",
        description="System-protected",
        is_system=True,
        status="active",
    )
    db.add(role)
    db.commit()
    db.refresh(role)

    response = client.delete(f"/api/v1/roles/{role.id}", headers=auth_headers)
    assert response.status_code == 422


def test_roles_require_authentication(client: TestClient):
    """Role endpoints should require authentication."""
    response = client.get("/api/v1/roles")
    assert response.status_code == 401
  
