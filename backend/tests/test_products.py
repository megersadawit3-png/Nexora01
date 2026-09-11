"""
Tests for product, category, unit, and formula endpoints.
"""

from fastapi.testclient import TestClient


def _create_unit(client, headers, code="kg"):
    """Helper: create a unit."""
    return client.post(
        "/api/v1/units",
        headers=headers,
        json={"name": "Kilogram", "symbol": code},
    ).json()["data"]


def _create_category(client, headers, code="CAT-001"):
    """Helper: create a category."""
    return client.post(
        "/api/v1/product-categories",
        headers=headers,
        json={"name": "Test Category", "code": code},
    ).json()["data"]


# ==========================================
# Units
# ==========================================

def test_create_unit(client: TestClient, auth_headers: dict):
    """Creating a unit should succeed."""
    response = client.post(
        "/api/v1/units",
        headers=auth_headers,
        json={"name": "Kilogram", "symbol": "kg"},
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["data"]["name"] == "Kilogram"
    assert data["data"]["symbol"] == "kg"


def test_list_units(client: TestClient, auth_headers: dict):
    """Listing units should work."""
    _create_unit(client, auth_headers)
    response = client.get("/api/v1/units", headers=auth_headers)
    assert response.status_code == 200
    assert isinstance(response.json()["data"], list)


def test_update_unit(client: TestClient, auth_headers: dict):
    """Updating a unit should persist."""
    unit = _create_unit(client, auth_headers, "L")
    response = client.patch(
        f"/api/v1/units/{unit['id']}",
        headers=auth_headers,
        json={"name": "Liter"},
    )
    assert response.status_code == 200
    assert response.json()["data"]["name"] == "Liter"


# ==========================================
# Categories
# ==========================================

def test_create_category(client: TestClient, auth_headers: dict):
    """Creating a category should succeed."""
    response = client.post(
        "/api/v1/product-categories",
        headers=auth_headers,
        json={"name": "Beverages", "code": "BEV"},
    )
    assert response.status_code == 201
    assert response.json()["data"]["name"] == "Beverages"


def test_list_categories(client: TestClient, auth_headers: dict):
    """Listing categories should work."""
    _create_category(client, auth_headers, "CAT-LIST")
    response = client.get("/api/v1/product-categories", headers=auth_headers)
    assert response.status_code == 200
    assert isinstance(response.json()["data"], list)


# ==========================================
# Products
# ==========================================

def test_create_finished_product(client: TestClient, auth_headers: dict):
    """Create a finished product."""
    unit = _create_unit(client, auth_headers, "pcs")
    response = client.post(
        "/api/v1/products",
        headers=auth_headers,
        json={
            "code": "PRD-001",
            "name": "Bottled Water 1L",
            "unit_id": unit["id"],
            "product_type": "finished",
        },
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["data"]["code"] == "PRD-001"
    assert data["data"]["product_type"] == "finished"


def test_create_material_product(client: TestClient, auth_headers: dict):
    """Create a material product."""
    unit = _create_unit(client, auth_headers, "kg2")
    response = client.post(
        "/api/v1/products",
        headers=auth_headers,
        json={
            "code": "MAT-001",
            "name": "Plastic Resin",
            "unit_id": unit["id"],
            "product_type": "material",
        },
    )
    assert response.status_code == 201
    assert response.json()["data"]["product_type"] == "material"


def test_create_duplicate_product_code(client: TestClient, auth_headers: dict):
    """Duplicate product code should be rejected."""
    unit = _create_unit(client, auth_headers, "u1")
    payload = {
        "code": "PRD-DUP",
        "name": "Test",
        "unit_id": unit["id"],
        "product_type": "finished",
    }
    first = client.post("/api/v1/products", headers=auth_headers, json=payload)
    assert first.status_code == 201

    second = client.post("/api/v1/products", headers=auth_headers, json=payload)
    assert second.status_code == 409


def test_list_products(client: TestClient, auth_headers: dict):
    """Listing products should return paginated response."""
    response = client.get("/api/v1/products", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "meta" in data


def test_filter_products_by_type(client: TestClient, auth_headers: dict):
    """Filtering by product_type should work."""
    unit = _create_unit(client, auth_headers, "u2")
    client.post(
        "/api/v1/products",
        headers=auth_headers,
        json={
            "code": "F-001",
            "name": "Finished",
            "unit_id": unit["id"],
            "product_type": "finished",
        },
    )
    client.post(
        "/api/v1/products",
        headers=auth_headers,
        json={
            "code": "M-001",
            "name": "Material",
            "unit_id": unit["id"],
            "product_type": "material",
        },
    )

    response = client.get(
        "/api/v1/products?product_type=material", headers=auth_headers
    )
    assert response.status_code == 200
    items = response.json()["data"]
    assert all(p["product_type"] in ("material", "both") for p in items)


def test_update_product(client: TestClient, auth_headers: dict):
    """Update a product's name."""
    unit = _create_unit(client, auth_headers, "u3")
    create = client.post(
        "/api/v1/products",
        headers=auth_headers,
        json={
            "code": "UPD-001",
            "name": "Old Name",
            "unit_id": unit["id"],
        },
    )
    product_id = create.json()["data"]["id"]

    response = client.patch(
        f"/api/v1/products/{product_id}",
        headers=auth_headers,
        json={"name": "New Name"},
    )
    assert response.status_code == 200
    assert response.json()["data"]["name"] == "New Name"


def test_deactivate_product(client: TestClient, auth_headers: dict):
    """Deactivate a product."""
    unit = _create_unit(client, auth_headers, "u4")
    create = client.post(
        "/api/v1/products",
        headers=auth_headers,
        json={
            "code": "DEL-001",
            "name": "To Delete",
            "unit_id": unit["id"],
        },
    )
    product_id = create.json()["data"]["id"]

    response = client.delete(f"/api/v1/products/{product_id}", headers=auth_headers)
    assert response.status_code == 200

    check = client.get(f"/api/v1/products/{product_id}", headers=auth_headers)
    assert check.json()["data"]["status"] == "inactive"


# ==========================================
# Formulas
# ==========================================

def test_create_formula(client: TestClient, auth_headers: dict):
    """Create a formula for a finished product with material items."""
    unit = _create_unit(client, auth_headers, "kg3")
    material_unit = _create_unit(client, auth_headers, "g")

    # Create material
    material = client.post(
        "/api/v1/products",
        headers=auth_headers,
        json={
            "code": "MAT-F",
            "name": "Material for Formula",
            "unit_id": material_unit["id"],
            "product_type": "material",
        },
    ).json()["data"]

    # Create finished product
    finished = client.post(
        "/api/v1/products",
        headers=auth_headers,
        json={
            "code": "FIN-F",
            "name": "Finished with Formula",
            "unit_id": unit["id"],
            "product_type": "finished",
        },
    ).json()["data"]

    # Create formula
    response = client.post(
        f"/api/v1/products/{finished['id']}/formulas",
        headers=auth_headers,
        json={
            "name": "Standard",
            "output_quantity": 100,
            "output_unit_id": unit["id"],
            "items": [
                {
                    "material_product_id": material["id"],
                    "unit_id": material_unit["id"],
                    "quantity_per_output": 25,
                }
            ],
        },
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["data"]["status"] == "draft"
    assert data["data"]["version"] == 1
    assert len(data["data"]["items"]) == 1


def test_cannot_use_finished_as_material(client: TestClient, auth_headers: dict):
    """Cannot use a finished-only product as a material in a formula."""
    unit = _create_unit(client, auth_headers, "kg4")

    other_finished = client.post(
        "/api/v1/products",
        headers=auth_headers,
        json={
            "code": "FIN-X",
            "name": "Another Finished",
            "unit_id": unit["id"],
            "product_type": "finished",
        },
    ).json()["data"]

    target = client.post(
        "/api/v1/products",
        headers=auth_headers,
        json={
            "code": "FIN-Y",
            "name": "Target",
            "unit_id": unit["id"],
            "product_type": "finished",
        },
    ).json()["data"]

    response = client.post(
        f"/api/v1/products/{target['id']}/formulas",
        headers=auth_headers,
        json={
            "name": "Bad",
            "output_quantity": 10,
            "output_unit_id": unit["id"],
            "items": [
                {
                    "material_product_id": other_finished["id"],
                    "unit_id": unit["id"],
                    "quantity_per_output": 5,
                }
            ],
        },
    )
    assert response.status_code == 422


def test_cannot_reference_self_in_formula(client: TestClient, auth_headers: dict):
    """Product cannot reference itself as a material."""
    unit = _create_unit(client, auth_headers, "kg5")
    product = client.post(
        "/api/v1/products",
        headers=auth_headers,
        json={
            "code": "SELF-1",
            "name": "Self Reference",
            "unit_id": unit["id"],
            "product_type": "both",
        },
    ).json()["data"]

    response = client.post(
        f"/api/v1/products/{product['id']}/formulas",
        headers=auth_headers,
        json={
            "name": "Bad",
            "output_quantity": 10,
            "output_unit_id": unit["id"],
            "items": [
                {
                    "material_product_id": product["id"],
                    "unit_id": unit["id"],
                    "quantity_per_output": 5,
                }
            ],
        },
    )
    assert response.status_code == 422


def test_approve_formula(client: TestClient, auth_headers: dict):
    """Approve a draft formula."""
    unit = _create_unit(client, auth_headers, "kg6")
    material_unit = _create_unit(client, auth_headers, "g2")

    material = client.post(
        "/api/v1/products",
        headers=auth_headers,
        json={
            "code": "MAT-A",
            "name": "Material",
            "unit_id": material_unit["id"],
            "product_type": "material",
        },
    ).json()["data"]

    product = client.post(
        "/api/v1/products",
        headers=auth_headers,
        json={
            "code": "FIN-A",
            "name": "Finished",
            "unit_id": unit["id"],
            "product_type": "finished",
        },
    ).json()["data"]

    formula = client.post(
        f"/api/v1/products/{product['id']}/formulas",
        headers=auth_headers,
        json={
            "name": "To Approve",
            "output_quantity": 100,
            "output_unit_id": unit["id"],
            "items": [
                {
                    "material_product_id": material["id"],
                    "unit_id": material_unit["id"],
                    "quantity_per_output": 50,
                }
            ],
        },
    ).json()["data"]

    response = client.post(
        f"/api/v1/formulas/{formula['id']}/approve", headers=auth_headers
    )
    assert response.status_code == 200
    assert response.json()["data"]["status"] == "active"


def test_list_formulas(client: TestClient, auth_headers: dict):
    """List all formulas for a product."""
    unit = _create_unit(client, auth_headers, "kg7")
    product = client.post(
        "/api/v1/products",
        headers=auth_headers,
        json={
            "code": "FORM-L",
            "name": "Product",
            "unit_id": unit["id"],
            "product_type": "finished",
        },
    ).json()["data"]

    response = client.get(
        f"/api/v1/products/{product['id']}/formulas", headers=auth_headers
    )
    assert response.status_code == 200
    assert isinstance(response.json()["data"], list)
    
