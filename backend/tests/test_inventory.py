"""
Tests for inventory endpoints: warehouses, stock, movements.
"""

from fastapi.testclient import TestClient


def _create_unit(client, headers, symbol="kg"):
    return client.post(
        "/api/v1/units",
        headers=headers,
        json={"name": "Kilogram", "symbol": symbol},
    ).json()["data"]


def _create_product(client, headers, unit_id, code="PRD-INV-001"):
    return client.post(
        "/api/v1/products",
        headers=headers,
        json={
            "code": code,
            "name": "Test Product",
            "unit_id": unit_id,
            "product_type": "finished",
        },
    ).json()["data"]


def _create_warehouse(client, headers, code="WH-001"):
    return client.post(
        "/api/v1/warehouses",
        headers=headers,
        json={"name": "Main Warehouse", "code": code},
    ).json()["data"]


# ==========================================
# Warehouses
# ==========================================

def test_create_warehouse(client: TestClient, auth_headers: dict):
    """Creating a warehouse should succeed."""
    response = client.post(
        "/api/v1/warehouses",
        headers=auth_headers,
        json={"name": "Main WH", "code": "WH-MAIN"},
    )
    assert response.status_code == 201, response.text
    assert response.json()["data"]["name"] == "Main WH"


def test_list_warehouses(client: TestClient, auth_headers: dict):
    """Listing warehouses should work."""
    _create_warehouse(client, auth_headers, "WH-LIST-1")
    response = client.get("/api/v1/warehouses", headers=auth_headers)
    assert response.status_code == 200
    assert isinstance(response.json()["data"], list)


def test_get_warehouse(client: TestClient, auth_headers: dict):
    """Get warehouse by ID."""
    wh = _create_warehouse(client, auth_headers, "WH-GET-1")
    response = client.get(f"/api/v1/warehouses/{wh['id']}", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["data"]["id"] == wh["id"]


def test_update_warehouse(client: TestClient, auth_headers: dict):
    """Update a warehouse."""
    wh = _create_warehouse(client, auth_headers, "WH-UPD-1")
    response = client.patch(
        f"/api/v1/warehouses/{wh['id']}",
        headers=auth_headers,
        json={"name": "Updated Name"},
    )
    assert response.status_code == 200
    assert response.json()["data"]["name"] == "Updated Name"


def test_deactivate_warehouse(client: TestClient, auth_headers: dict):
    """Deactivate a warehouse."""
    wh = _create_warehouse(client, auth_headers, "WH-DEL-1")
    response = client.delete(f"/api/v1/warehouses/{wh['id']}", headers=auth_headers)
    assert response.status_code == 200

    check = client.get(f"/api/v1/warehouses/{wh['id']}", headers=auth_headers)
    assert check.json()["data"]["status"] == "inactive"


def test_duplicate_warehouse_code(client: TestClient, auth_headers: dict):
    """Duplicate warehouse code should be rejected."""
    _create_warehouse(client, auth_headers, "WH-DUP")
    response = client.post(
        "/api/v1/warehouses",
        headers=auth_headers,
        json={"name": "Another", "code": "WH-DUP"},
    )
    assert response.status_code == 409


# ==========================================
# Stock Receipt
# ==========================================

def test_stock_receipt(client: TestClient, auth_headers: dict):
    """Receiving stock should create movements and update balance."""
    unit = _create_unit(client, auth_headers, "kgR")
    product = _create_product(client, auth_headers, unit["id"], "PRD-R-001")
    wh = _create_warehouse(client, auth_headers, "WH-R-001")

    response = client.post(
        "/api/v1/stock-receipts",
        headers=auth_headers,
        json={
            "warehouse_id": wh["id"],
            "reference_number": "GRN-TEST-001",
            "items": [
                {
                    "product_id": product["id"],
                    "quantity": 100,
                    "unit_id": unit["id"],
                }
            ],
        },
    )
    assert response.status_code == 201, response.text
    movements = response.json()["data"]
    assert len(movements) == 1
    assert movements[0]["movement_type"] == "receipt"
    assert float(movements[0]["quantity"]) == 100
    assert float(movements[0]["balance_after"]) == 100


def test_stock_receipt_negative_quantity(client: TestClient, auth_headers: dict):
    """Negative receipt quantity should fail."""
    unit = _create_unit(client, auth_headers, "kgR2")
    product = _create_product(client, auth_headers, unit["id"], "PRD-R-002")
    wh = _create_warehouse(client, auth_headers, "WH-R-002")

    response = client.post(
        "/api/v1/stock-receipts",
        headers=auth_headers,
        json={
            "warehouse_id": wh["id"],
            "items": [
                {
                    "product_id": product["id"],
                    "quantity": -50,
                    "unit_id": unit["id"],
                }
            ],
        },
    )
    assert response.status_code == 422


# ==========================================
# Stock Balance
# ==========================================

def test_stock_balance_after_receipt(client: TestClient, auth_headers: dict):
    """Stock balance should reflect received quantity."""
    unit = _create_unit(client, auth_headers, "kgB")
    product = _create_product(client, auth_headers, unit["id"], "PRD-B-001")
    wh = _create_warehouse(client, auth_headers, "WH-B-001")

    client.post(
        "/api/v1/stock-receipts",
        headers=auth_headers,
        json={
            "warehouse_id": wh["id"],
            "items": [
                {
                    "product_id": product["id"],
                    "quantity": 250,
                    "unit_id": unit["id"],
                }
            ],
        },
    )

    response = client.get(
        f"/api/v1/warehouses/{wh['id']}/stock", headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert len(data) == 1
    assert float(data[0]["quantity"]) == 250


def test_get_product_stock(client: TestClient, auth_headers: dict):
    """Get stock for a specific product across warehouses."""
    unit = _create_unit(client, auth_headers, "kgPS")
    product = _create_product(client, auth_headers, unit["id"], "PRD-PS-001")
    wh1 = _create_warehouse(client, auth_headers, "WH-PS-1")
    wh2 = _create_warehouse(client, auth_headers, "WH-PS-2")

    client.post(
        "/api/v1/stock-receipts",
        headers=auth_headers,
        json={
            "warehouse_id": wh1["id"],
            "items": [
                {"product_id": product["id"], "quantity": 100, "unit_id": unit["id"]}
            ],
        },
    )
    client.post(
        "/api/v1/stock-receipts",
        headers=auth_headers,
        json={
            "warehouse_id": wh2["id"],
            "items": [
                {"product_id": product["id"], "quantity": 50, "unit_id": unit["id"]}
            ],
        },
    )

    response = client.get(
        f"/api/v1/products/{product['id']}/stock", headers=auth_headers
    )
    assert response.status_code == 200
    balances = response.json()["data"]
    assert len(balances) == 2
    total = sum(float(b["quantity"]) for b in balances)
    assert total == 150


# ==========================================
# Stock Adjustment
# ==========================================

def test_stock_adjustment_positive(client: TestClient, auth_headers: dict):
    """Positive adjustment increases stock."""
    unit = _create_unit(client, auth_headers, "kgA1")
    product = _create_product(client, auth_headers, unit["id"], "PRD-A-001")
    wh = _create_warehouse(client, auth_headers, "WH-A-001")

    response = client.post(
        "/api/v1/stock-adjustments",
        headers=auth_headers,
        json={
            "warehouse_id": wh["id"],
            "reason": "Physical count found extra",
            "items": [
                {
                    "product_id": product["id"],
                    "quantity": 30,
                    "unit_id": unit["id"],
                }
            ],
        },
    )
    assert response.status_code == 201
    assert response.json()["data"][0]["movement_type"] == "adjustment"


def test_stock_adjustment_negative_insufficient(client: TestClient, auth_headers: dict):
    """Adjustment cannot make stock negative."""
    unit = _create_unit(client, auth_headers, "kgA2")
    product = _create_product(client, auth_headers, unit["id"], "PRD-A-002")
    wh = _create_warehouse(client, auth_headers, "WH-A-002")

    # Try to adjust down without any stock
    response = client.post(
        "/api/v1/stock-adjustments",
        headers=auth_headers,
        json={
            "warehouse_id": wh["id"],
            "reason": "Testing negative",
            "items": [
                {
                    "product_id": product["id"],
                    "quantity": -10,
                    "unit_id": unit["id"],
                }
            ],
        },
    )
    assert response.status_code == 422


def test_stock_adjustment_requires_reason(client: TestClient, auth_headers: dict):
    """Adjustment must have a reason."""
    unit = _create_unit(client, auth_headers, "kgA3")
    product = _create_product(client, auth_headers, unit["id"], "PRD-A-003")
    wh = _create_warehouse(client, auth_headers, "WH-A-003")

    response = client.post(
        "/api/v1/stock-adjustments",
        headers=auth_headers,
        json={
            "warehouse_id": wh["id"],
            "reason": "",
            "items": [
                {
                    "product_id": product["id"],
                    "quantity": 10,
                    "unit_id": unit["id"],
                }
            ],
        },
    )
    assert response.status_code == 422


# ==========================================
# Stock Transfer
# ==========================================

def test_stock_transfer(client: TestClient, auth_headers: dict):
    """Transfer stock between warehouses."""
    unit = _create_unit(client, auth_headers, "kgT")
    product = _create_product(client, auth_headers, unit["id"], "PRD-T-001")
    source = _create_warehouse(client, auth_headers, "WH-T-SRC")
    dest = _create_warehouse(client, auth_headers, "WH-T-DST")

    # Receive 100 to source
    client.post(
        "/api/v1/stock-receipts",
        headers=auth_headers,
        json={
            "warehouse_id": source["id"],
            "items": [
                {"product_id": product["id"], "quantity": 100, "unit_id": unit["id"]}
            ],
        },
    )

    # Transfer 40 to dest
    response = client.post(
        "/api/v1/stock-transfers",
        headers=auth_headers,
        json={
            "source_warehouse_id": source["id"],
            "destination_warehouse_id": dest["id"],
            "reason": "Rebalancing",
            "items": [
                {"product_id": product["id"], "quantity": 40, "unit_id": unit["id"]}
            ],
        },
    )
    assert response.status_code == 201, response.text
    movements = response.json()["data"]
    assert len(movements) == 2

    # Verify balances
    src_bal = client.get(
        f"/api/v1/warehouses/{source['id']}/stock", headers=auth_headers
    ).json()["data"]
    dst_bal = client.get(
        f"/api/v1/warehouses/{dest['id']}/stock", headers=auth_headers
    ).json()["data"]
    assert float(src_bal[0]["quantity"]) == 60
    assert float(dst_bal[0]["quantity"]) == 40


def test_stock_transfer_same_warehouse(client: TestClient, auth_headers: dict):
    """Transfer to same warehouse should fail."""
    unit = _create_unit(client, auth_headers, "kgT2")
    product = _create_product(client, auth_headers, unit["id"], "PRD-T-002")
    wh = _create_warehouse(client, auth_headers, "WH-T-002")

    response = client.post(
        "/api/v1/stock-transfers",
        headers=auth_headers,
        json={
            "source_warehouse_id": wh["id"],
            "destination_warehouse_id": wh["id"],
            "items": [
                {"product_id": product["id"], "quantity": 10, "unit_id": unit["id"]}
            ],
        },
    )
    assert response.status_code == 422


# ==========================================
# Stock Movements
# ==========================================

def test_list_stock_movements(client: TestClient, auth_headers: dict):
    """List stock movements should work."""
    response = client.get("/api/v1/stock-movements", headers=auth_headers)
    assert response.status_code == 200
    assert "data" in response.json()
    assert "meta" in response.json()


def test_movements_filtered_by_product(client: TestClient, auth_headers: dict):
    """Movements can be filtered by product_id."""
    unit = _create_unit(client, auth_headers, "kgF")
    product = _create_product(client, auth_headers, unit["id"], "PRD-F-001")
    wh = _create_warehouse(client, auth_headers, "WH-F-001")

    client.post(
        "/api/v1/stock-receipts",
        headers=auth_headers,
        json={
            "warehouse_id": wh["id"],
            "items": [
                {"product_id": product["id"], "quantity": 10, "unit_id": unit["id"]}
            ],
        },
    )

    response = client.get(
        f"/api/v1/stock-movements?product_id={product['id']}",
        headers=auth_headers,
    )
    assert response.status_code == 200
    items = response.json()["data"]
    assert all(m["product_id"] == product["id"] for m in items)


# ==========================================
# Inventory Summary
# ==========================================

def test_inventory_summary(client: TestClient, auth_headers: dict):
    """Summary endpoint should return dashboard metrics."""
    response = client.get("/api/v1/inventory/summary", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()["data"]
    assert "total_products" in data
    assert "warehouse_count" in data
    assert "low_stock_count" in data
    assert "out_of_stock_count" in data
