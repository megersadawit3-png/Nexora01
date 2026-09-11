"""
Tests for sales endpoints: customers and sales orders.
"""

from fastapi.testclient import TestClient


def _create_unit(client, headers, symbol="pcs"):
    return client.post(
        "/api/v1/units",
        headers=headers,
        json={"name": "Pieces", "symbol": symbol},
    ).json()["data"]


def _create_product(client, headers, unit_id, code="PRD-S-001", price=100):
    return client.post(
        "/api/v1/products",
        headers=headers,
        json={
            "code": code,
            "name": f"Product {code}",
            "unit_id": unit_id,
            "product_type": "finished",
        },
    ).json()["data"]


def _create_warehouse(client, headers, code="WH-S-001"):
    return client.post(
        "/api/v1/warehouses",
        headers=headers,
        json={"name": "Sales WH", "code": code},
    ).json()["data"]


def _create_customer(client, headers, code="CUST-001"):
    return client.post(
        "/api/v1/customers",
        headers=headers,
        json={"code": code, "name": f"Customer {code}"},
    ).json()["data"]


def _receive_stock(client, headers, wh_id, product_id, unit_id, qty=1000):
    return client.post(
        "/api/v1/stock-receipts",
        headers=headers,
        json={
            "warehouse_id": wh_id,
            "items": [
                {"product_id": product_id, "quantity": qty, "unit_id": unit_id}
            ],
        },
    )


# ==========================================
# Customers
# ==========================================

def test_create_customer(client: TestClient, auth_headers: dict):
    """Creating a customer should succeed."""
    response = client.post(
        "/api/v1/customers",
        headers=auth_headers,
        json={
            "code": "CUST-NEW",
            "name": "New Customer",
            "phone": "+251911000111",
        },
    )
    assert response.status_code == 201, response.text
    data = response.json()["data"]
    assert data["code"] == "CUST-NEW"
    assert data["name"] == "New Customer"


def test_duplicate_customer_code(client: TestClient, auth_headers: dict):
    """Duplicate customer code should be rejected."""
    _create_customer(client, auth_headers, "CUST-DUP")
    response = client.post(
        "/api/v1/customers",
        headers=auth_headers,
        json={"code": "CUST-DUP", "name": "Another"},
    )
    assert response.status_code == 409


def test_list_customers(client: TestClient, auth_headers: dict):
    """List customers with pagination."""
    response = client.get("/api/v1/customers", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "meta" in data


def test_update_customer(client: TestClient, auth_headers: dict):
    """Update customer details."""
    customer = _create_customer(client, auth_headers, "CUST-UPD")
    response = client.patch(
        f"/api/v1/customers/{customer['id']}",
        headers=auth_headers,
        json={"name": "Updated Customer"},
    )
    assert response.status_code == 200
    assert response.json()["data"]["name"] == "Updated Customer"


def test_deactivate_customer(client: TestClient, auth_headers: dict):
    """Deactivate a customer."""
    customer = _create_customer(client, auth_headers, "CUST-DEL")
    response = client.delete(
        f"/api/v1/customers/{customer['id']}", headers=auth_headers
    )
    assert response.status_code == 200

    check = client.get(f"/api/v1/customers/{customer['id']}", headers=auth_headers)
    assert check.json()["data"]["status"] == "inactive"


# ==========================================
# Sales Orders
# ==========================================

def test_create_sales_order(client: TestClient, auth_headers: dict):
    """Creating a sales order calculates totals correctly."""
    unit = _create_unit(client, auth_headers, "pcs1")
    product = _create_product(client, auth_headers, unit["id"], "PRD-SO-001")
    wh = _create_warehouse(client, auth_headers, "WH-SO-001")
    customer = _create_customer(client, auth_headers, "CUST-SO-001")

    response = client.post(
        "/api/v1/sales-orders",
        headers=auth_headers,
        json={
            "customer_id": customer["id"],
            "warehouse_id": wh["id"],
            "items": [
                {
                    "product_id": product["id"],
                    "unit_id": unit["id"],
                    "quantity": 10,
                    "unit_price": 250,
                }
            ],
            "discount": 100,
            "tax": 50,
        },
    )
    assert response.status_code == 201, response.text
    order = response.json()["data"]
    assert order["status"] == "draft"
    assert float(order["subtotal"]) == 2500
    assert float(order["discount"]) == 100
    assert float(order["tax"]) == 50
    # Total = 2500 - 100 + 50 = 2450
    assert float(order["total_amount"]) == 2450
    assert len(order["items"]) == 1
    assert float(order["items"][0]["line_total"]) == 2500


def test_create_order_without_items(client: TestClient, auth_headers: dict):
    """Order with no items should fail."""
    wh = _create_warehouse(client, auth_headers, "WH-EMPTY")
    response = client.post(
        "/api/v1/sales-orders",
        headers=auth_headers,
        json={"warehouse_id": wh["id"], "items": []},
    )
    assert response.status_code == 422


def test_confirm_order_insufficient_stock(client: TestClient, auth_headers: dict):
    """Confirming with insufficient stock should fail."""
    unit = _create_unit(client, auth_headers, "pcs2")
    product = _create_product(client, auth_headers, unit["id"], "PRD-SO-002")
    wh = _create_warehouse(client, auth_headers, "WH-SO-002")

    # Create order for 100 but stock is 10
    _receive_stock(client, auth_headers, wh["id"], product["id"], unit["id"], qty=10)

    order = client.post(
        "/api/v1/sales-orders",
        headers=auth_headers,
        json={
            "warehouse_id": wh["id"],
            "items": [
                {
                    "product_id": product["id"],
                    "unit_id": unit["id"],
                    "quantity": 100,
                    "unit_price": 50,
                }
            ],
        },
    ).json()["data"]

    response = client.post(
        f"/api/v1/sales-orders/{order['id']}/confirm", headers=auth_headers
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INSUFFICIENT_STOCK"


def test_full_sales_flow(client: TestClient, auth_headers: dict):
    """Complete flow: create, confirm, complete, verify stock deduction."""
    unit = _create_unit(client, auth_headers, "pcs3")
    product = _create_product(client, auth_headers, unit["id"], "PRD-SO-003")
    wh = _create_warehouse(client, auth_headers, "WH-SO-003")
    customer = _create_customer(client, auth_headers, "CUST-SO-003")

    _receive_stock(client, auth_headers, wh["id"], product["id"], unit["id"], qty=500)

    order = client.post(
        "/api/v1/sales-orders",
        headers=auth_headers,
        json={
            "customer_id": customer["id"],
            "warehouse_id": wh["id"],
            "items": [
                {
                    "product_id": product["id"],
                    "unit_id": unit["id"],
                    "quantity": 30,
                    "unit_price": 200,
                }
            ],
        },
    ).json()["data"]
    assert order["status"] == "draft"

    # Confirm
    resp = client.post(
        f"/api/v1/sales-orders/{order['id']}/confirm", headers=auth_headers
    )
    assert resp.status_code == 200
    assert resp.json()["data"]["status"] == "confirmed"

    # Complete
    resp = client.post(
        f"/api/v1/sales-orders/{order['id']}/complete", headers=auth_headers
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["data"]["status"] == "completed"

    # Verify stock deduction: 500 - 30 = 470
    stock = client.get(
        f"/api/v1/warehouses/{wh['id']}/stock", headers=auth_headers
    ).json()["data"]
    product_stock = [s for s in stock if s["product_id"] == product["id"]]
    assert len(product_stock) == 1
    assert float(product_stock[0]["quantity"]) == 470


def test_cannot_update_confirmed_order(client: TestClient, auth_headers: dict):
    """Confirmed orders cannot be edited."""
    unit = _create_unit(client, auth_headers, "pcs4")
    product = _create_product(client, auth_headers, unit["id"], "PRD-SO-004")
    wh = _create_warehouse(client, auth_headers, "WH-SO-004")
    _receive_stock(client, auth_headers, wh["id"], product["id"], unit["id"])

    order = client.post(
        "/api/v1/sales-orders",
        headers=auth_headers,
        json={
            "warehouse_id": wh["id"],
            "items": [
                {
                    "product_id": product["id"],
                    "unit_id": unit["id"],
                    "quantity": 5,
                    "unit_price": 100,
                }
            ],
        },
    ).json()["data"]

    client.post(f"/api/v1/sales-orders/{order['id']}/confirm", headers=auth_headers)

    response = client.patch(
        f"/api/v1/sales-orders/{order['id']}",
        headers=auth_headers,
        json={"discount": 50},
    )
    assert response.status_code == 422


def test_cancel_draft_order(client: TestClient, auth_headers: dict):
    """Draft order can be cancelled."""
    unit = _create_unit(client, auth_headers, "pcs5")
    product = _create_product(client, auth_headers, unit["id"], "PRD-SO-005")
    wh = _create_warehouse(client, auth_headers, "WH-SO-005")

    order = client.post(
        "/api/v1/sales-orders",
        headers=auth_headers,
        json={
            "warehouse_id": wh["id"],
            "items": [
                {
                    "product_id": product["id"],
                    "unit_id": unit["id"],
                    "quantity": 5,
                    "unit_price": 100,
                }
            ],
        },
    ).json()["data"]

    response = client.post(
        f"/api/v1/sales-orders/{order['id']}/cancel", headers=auth_headers
    )
    assert response.status_code == 200

    check = client.get(
        f"/api/v1/sales-orders/{order['id']}", headers=auth_headers
    )
    assert check.json()["data"]["status"] == "cancelled"


def test_cannot_cancel_completed_order(client: TestClient, auth_headers: dict):
    """Completed order cannot be cancelled."""
    unit = _create_unit(client, auth_headers, "pcs6")
    product = _create_product(client, auth_headers, unit["id"], "PRD-SO-006")
    wh = _create_warehouse(client, auth_headers, "WH-SO-006")
    _receive_stock(client, auth_headers, wh["id"], product["id"], unit["id"])

    order = client.post(
        "/api/v1/sales-orders",
        headers=auth_headers,
        json={
            "warehouse_id": wh["id"],
            "items": [
                {
                    "product_id": product["id"],
                    "unit_id": unit["id"],
                    "quantity": 5,
                    "unit_price": 100,
                }
            ],
        },
    ).json()["data"]

    client.post(f"/api/v1/sales-orders/{order['id']}/confirm", headers=auth_headers)
    client.post(f"/api/v1/sales-orders/{order['id']}/complete", headers=auth_headers)

    response = client.post(
        f"/api/v1/sales-orders/{order['id']}/cancel", headers=auth_headers
    )
    assert response.status_code == 422


def test_list_sales_orders(client: TestClient, auth_headers: dict):
    """List sales orders with pagination."""
    response = client.get("/api/v1/sales-orders", headers=auth_headers)
    assert response.status_code == 200
    assert "data" in response.json()
    assert "meta" in response.json()


def test_customer_sales_history(client: TestClient, auth_headers: dict):
    """Fetch sales history for a specific customer."""
    unit = _create_unit(client, auth_headers, "pcs7")
    product = _create_product(client, auth_headers, unit["id"], "PRD-SO-007")
    wh = _create_warehouse(client, auth_headers, "WH-SO-007")
    customer = _create_customer(client, auth_headers, "CUST-SO-007")

    client.post(
        "/api/v1/sales-orders",
        headers=auth_headers,
        json={
            "customer_id": customer["id"],
            "warehouse_id": wh["id"],
            "items": [
                {
                    "product_id": product["id"],
                    "unit_id": unit["id"],
                    "quantity": 5,
                    "unit_price": 100,
                }
            ],
        },
    )

    response = client.get(
        f"/api/v1/customers/{customer['id']}/sales-orders",
        headers=auth_headers,
    )
    assert response.status_code == 200
    items = response.json()["data"]
    assert len(items) >= 1
    assert all(o["customer_id"] == customer["id"] for o in items)
