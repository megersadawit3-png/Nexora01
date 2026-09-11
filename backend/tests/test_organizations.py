"""
Tests for organization, branch, and department endpoints.
"""

from fastapi.testclient import TestClient

from src.models.organization import Organization


def test_get_organization(
    client: TestClient, auth_headers: dict, sample_organization: Organization
):
    """Fetching the current organization should work."""
    response = client.get(
        f"/api/v1/organizations/{sample_organization.id}", headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["data"]["id"] == sample_organization.id
    assert data["data"]["name"] == sample_organization.name


def test_update_organization(
    client: TestClient, auth_headers: dict, sample_organization: Organization
):
    """Updating organization details should persist."""
    response = client.patch(
        f"/api/v1/organizations/{sample_organization.id}",
        headers=auth_headers,
        json={"name": "Updated Org Name", "phone": "+251911000000"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["data"]["name"] == "Updated Org Name"
    assert data["data"]["phone"] == "+251911000000"


def test_get_other_organization_denied(
    client: TestClient, auth_headers: dict
):
    """Accessing another organization should be denied."""
    response = client.get(
        "/api/v1/organizations/00000000-0000-0000-0000-000000000000",
        headers=auth_headers,
    )
    assert response.status_code in (403, 404)


# ==========================================
# Branches
# ==========================================

def test_list_branches(
    client: TestClient, auth_headers: dict, sample_organization: Organization
):
    """Listing branches should return sample branch."""
    response = client.get("/api/v1/branches", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data["data"], list)
    assert len(data["data"]) >= 1


def test_create_branch(client: TestClient, auth_headers: dict):
    """Creating a branch should succeed."""
    response = client.post(
        "/api/v1/branches",
        headers=auth_headers,
        json={
            "name": "New Branch",
            "code": "BR-NEW-001",
            "address": "Test Address",
            "phone": "+251922000000",
        },
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["data"]["name"] == "New Branch"
    assert data["data"]["code"] == "BR-NEW-001"


def test_create_duplicate_branch(client: TestClient, auth_headers: dict):
    """Duplicate branch code should be rejected."""
    payload = {"name": "Dup Branch", "code": "BR-DUP-001"}
    first = client.post("/api/v1/branches", headers=auth_headers, json=payload)
    assert first.status_code == 201

    second = client.post("/api/v1/branches", headers=auth_headers, json=payload)
    assert second.status_code == 409


def test_get_branch(
    client: TestClient, auth_headers: dict, sample_organization: Organization
):
    """Fetching a branch should return its details."""
    list_resp = client.get("/api/v1/branches", headers=auth_headers)
    branch = list_resp.json()["data"][0]

    response = client.get(f"/api/v1/branches/{branch['id']}", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["data"]["id"] == branch["id"]


def test_update_branch(client: TestClient, auth_headers: dict):
    """Updating a branch should persist changes."""
    create = client.post(
        "/api/v1/branches",
        headers=auth_headers,
        json={"name": "Update Me", "code": "BR-UPD-001"},
    )
    branch_id = create.json()["data"]["id"]

    response = client.patch(
        f"/api/v1/branches/{branch_id}",
        headers=auth_headers,
        json={"name": "Updated Branch"},
    )
    assert response.status_code == 200
    assert response.json()["data"]["name"] == "Updated Branch"


def test_deactivate_branch(client: TestClient, auth_headers: dict):
    """Deactivating a branch should set status to inactive."""
    create = client.post(
        "/api/v1/branches",
        headers=auth_headers,
        json={"name": "To Deactivate", "code": "BR-DEL-001"},
    )
    branch_id = create.json()["data"]["id"]

    response = client.delete(f"/api/v1/branches/{branch_id}", headers=auth_headers)
    assert response.status_code == 200

    check = client.get(f"/api/v1/branches/{branch_id}", headers=auth_headers)
    assert check.json()["data"]["status"] == "inactive"


# ==========================================
# Departments
# ==========================================

def test_list_departments(
    client: TestClient, auth_headers: dict, sample_organization: Organization
):
    """Listing departments should return sample department."""
    response = client.get("/api/v1/departments", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data["data"], list)
    assert len(data["data"]) >= 1


def test_create_department(client: TestClient, auth_headers: dict):
    """Creating a department should succeed."""
    response = client.post(
        "/api/v1/departments",
        headers=auth_headers,
        json={
            "name": "Finance Dept",
            "code": "DEP-FIN-001",
            "description": "Finance Department",
        },
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["data"]["name"] == "Finance Dept"
    assert data["data"]["code"] == "DEP-FIN-001"


def test_create_duplicate_department(client: TestClient, auth_headers: dict):
    """Duplicate department code should be rejected."""
    payload = {"name": "Dup Dept", "code": "DEP-DUP-001"}
    first = client.post("/api/v1/departments", headers=auth_headers, json=payload)
    assert first.status_code == 201

    second = client.post("/api/v1/departments", headers=auth_headers, json=payload)
    assert second.status_code == 409


def test_create_child_department(client: TestClient, auth_headers: dict):
    """Creating a child department should work with valid parent."""
    parent = client.post(
        "/api/v1/departments",
        headers=auth_headers,
        json={"name": "Parent Dept", "code": "DEP-PAR-001"},
    )
    parent_id = parent.json()["data"]["id"]

    response = client.post(
        "/api/v1/departments",
        headers=auth_headers,
        json={
            "name": "Child Dept",
            "code": "DEP-CHILD-001",
            "parent_department_id": parent_id,
        },
    )
    assert response.status_code == 201
    assert response.json()["data"]["parent_department_id"] == parent_id


def test_update_department(client: TestClient, auth_headers: dict):
    """Updating a department should persist changes."""
    create = client.post(
        "/api/v1/departments",
        headers=auth_headers,
        json={"name": "Update Dept", "code": "DEP-UPD-001"},
    )
    dept_id = create.json()["data"]["id"]

    response = client.patch(
        f"/api/v1/departments/{dept_id}",
        headers=auth_headers,
        json={"description": "Updated description"},
    )
    assert response.status_code == 200
    assert response.json()["data"]["description"] == "Updated description"


def test_deactivate_department(client: TestClient, auth_headers: dict):
    """Deactivating a department should set status to inactive."""
    create = client.post(
        "/api/v1/departments",
        headers=auth_headers,
        json={"name": "Del Dept", "code": "DEP-DEL-001"},
    )
    dept_id = create.json()["data"]["id"]

    response = client.delete(
        f"/api/v1/departments/{dept_id}", headers=auth_headers
    )
    assert response.status_code == 200

    check = client.get(f"/api/v1/departments/{dept_id}", headers=auth_headers)
    assert check.json()["data"]["status"] == "inactive"


# ==========================================
# Organization Structure
# ==========================================

def test_get_organization_structure(
    client: TestClient, auth_headers: dict, sample_organization: Organization
):
    """Structure endpoint should return organization with branches and departments."""
    response = client.get("/api/v1/organization/structure", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()["data"]
    assert "organization" in data
    assert "branches" in data
    assert "departments" in data
    assert data["organization"]["id"] == sample_organization.id


def test_organization_endpoints_require_auth(client: TestClient):
    """Organization endpoints should require authentication."""
    response = client.get("/api/v1/branches")
    assert response.status_code == 401

    response = client.get("/api/v1/departments")
    assert response.status_code == 401
