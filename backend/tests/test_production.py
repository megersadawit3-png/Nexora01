"""
Tests for production order endpoints.
"""

from fastapi.testclient import TestClient


def _setup_production_data(client, headers, suffix="1"):
    """Helper: create unit, material, finished product, active formula, warehouse."""
    unit = client.post(
        "/api/v1/units",
        headers=headers,
        json={"name": "Kilogram", "symbol": f"kg{suffix}"},
    ).json()["data"]

    material_unit = client.post(
        "/api/v1/units",
        headers=headers,
        json={"name": "Gram", "symbol": f"g{suffix}"},
    ).json()["data"]

    material = client.post(
        "/api/v1/products",
        headers=headers,
        json={
            "code": f"MAT-P{suffix}",
            "name": "Raw Material",
            "unit_id": material_unit["id"],
            "product_type": "material",
        },
    ).json()["data"]

    finished = client.post(
        "/api/v1/products",
        headers=headers,
        json={
            "code": f"FIN-P{suffix}",
            "name": "Finished Product",
            "unit_id": unit["id"],
            "product_type": "finished",
        },
    ).json()["data"]

    formula = client.post(
        f"/api/v1/products/{finished['id']}/formulas",
        headers=headers,
        json={
            "name": "Standard",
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

    # Approve formula
    client.post(f"/api/v1/formulas/{formula['id']}/approve", headers=headers)

    warehouse = client.post(
        "/api/v1/warehouses",
        headers=headers,
        json={"name": "Production WH", "code": f"WH-P{suffix}"},
    ).json()["data"]

    return {
        "unit": unit,
        "material_unit": material_unit,
        "material": material,
        "finished": finished,
        "formula": formula,
        "warehouse": warehouse,
    }


def test_create_production_order(client: TestClient, auth_headers: dict):
    """Creating a production order should calculate materials."""
    data = _setup_production_data(client, auth_headers, "1")

    response = client.post(
        "/api/v1/production-orders",
        headers=auth_headers,
        json={
            "product_id": data["finished"]["id"],
            "formula_id": data["formula"]["id"],
            "planned_quantity": 200,
            "warehouse_id": data["warehouse"]["id"],
            "output_unit_id": data["unit"]["id"],
            "grn_number": "GRN-PROD-001",
        },
    )
    assert response.status_code == 201, response.text
    order = response.json()["data"]
    assert order["status"] == "draft"
    assert float(order["quantity_planned"]) == 200
    assert len(order["materials"]) == 1
    # Formula: 100 output -> 50g material, so 200 output -> 100g
    assert float(order["materials"][0]["planned_quantity"]) == 100


def test_create_order_with_inactive_formula(client: TestClient, auth_headers: dict):
    """Draft formula should not be usable for production."""
    unit = client.post(
        "/api/v1/units",
        headers=auth_headers,
        json={"name": "kg", "symbol": "kgX"},
    ).json()["data"]
    material_unit = client.post(
        "/api/v1/units",
        headers=auth_headers,
        json={"name": "g", "symbol": "gX"},
    ).json()["data"]
    material = client.post(
        "/api/v1/products",
        headers=auth_headers,
        json={
            "code": "MAT-X1",
            "name": "M",
            "unit_id": material_unit["id"],
            "product_type": "material",
        },
    ).json()["data"]
    finished = client.post(
        "/api/v1/products",
        headers=auth_headers,
        json={
            "code": "FIN-X1",
            "name": "F",
            "unit_id": unit["id"],
            "product_type": "finished",
        },
    ).json()["data"]
    formula = client.post(
        f"/api/v1/products/{finished['id']}/formulas",
        headers=auth_headers,
        json={
            "name": "Draft",
            "output_quantity": 100,
            "output_unit_id": unit["id"],
            "items": [
                {
                    "material_product_id": material["id"],
                    "unit_id": material_unit["id"],
                    "quantity_per_output": 10,
                }
            ],
        },
    ).json()["data"]
    wh = client.post(
        "/api/v1/warehouses",
        headers=auth_headers,
        json={"name": "W", "code": "WH-X1"},
    ).json()["data"]

    response = client.post(
        "/api/v1/production-orders",
        headers=auth_headers,
        json={
            "product_id": finished["id"],
            "formula_id": formula["id"],
            "planned_quantity": 100,
            "warehouse_id": wh["id"],
            "output_unit_id": unit["id"],
        },
    )
    assert response.status_code == 422


def test_get_production_order(client: TestClient, auth_headers: dict):
    """Fetch a production order by ID."""
    data = _setup_production_data(client, auth_headers, "2")
    order = client.post(
        "/api/v1/production-orders",
        headers=auth_headers,
        json={
            "product_id": data["finished"]["id"],
            "formula_id": data["formula"]["id"],
            "planned_quantity": 100,
            "warehouse_id": data["warehouse"]["id"],
            "output_unit_id": data["unit"]["id"],
        },
    ).json()["data"]

    response = client.get(
        f"/api/v1/production-orders/{order['id']}", headers=auth_headers
    )
    assert response.status_code == 200
    assert response.json()["data"]["id"] == order["id"]


def test_list_production_orders(client: TestClient, auth_headers: dict):
    """List production orders with pagination."""
    response = client.get("/api/v1/production-orders", headers=auth_headers)
    assert response.status_code == 200
    assert "data" in response.json()
    assert "meta" in response.json()


def test_approve_production_order(client: TestClient, auth_headers: dict):
    """Approve transitions draft -> approved."""
    data = _setup_production_data(client, auth_headers, "3")
    order = client.post(
        "/api/v1/production-orders",
        headers=auth_headers,
        json={
            "product_id": data["finished"]["id"],
            "formula_id": data["formula"]["id"],
            "planned_quantity": 100,
            "warehouse_id": data["warehouse"]["id"],
            "output_unit_id": data["unit"]["id"],
        },
    ).json()["data"]

    response = client.post(
        f"/api/v1/production-orders/{order['id']}/approve", headers=auth_headers
    )
    assert response.status_code == 200
    assert response.json()["data"]["status"] == "approved"


def test_start_production_order(client: TestClient, auth_headers: dict):
    """Start transitions approved -> in_production."""
    data = _setup_production_data(client, auth_headers, "4")
    order = client.post(
        "/api/v1/production-orders",
        headers=auth_headers,
        json={
            "product_id": data["finished"]["id"],
            "formula_id": data["formula"]["id"],
            "planned_quantity": 100,
            "warehouse_id": data["warehouse"]["id"],
            "output_unit_id": data["unit"]["id"],
        },
    ).json()["data"]

    client.post(f"/api/v1/production-orders/{order['id']}/approve", headers=auth_headers)
    response = client.post(
        f"/api/v1/production-orders/{order['id']}/start", headers=auth_headers
    )
    assert response.status_code == 200
    assert response.json()["data"]["status"] == "in_production"


def test_cannot_start_draft(client: TestClient, auth_headers: dict):
    """Cannot start a draft order directly."""
    data = _setup_production_data(client, auth_headers, "5")
    order = client.post(
        "/api/v1/production-orders",
        headers=auth_headers,
        json={
            "product_id": data["finished"]["id"],
            "formula_id": data["formula"]["id"],
            "planned_quantity": 100,
            "warehouse_id": data["warehouse"]["id"],
            "output_unit_id": data["unit"]["id"],
        },
    ).json()["data"]

    response = client.post(
        f"/api/v1/production-orders/{order['id']}/start", headers=auth_headers
    )
    assert response.status_code == 422


def test_get_material_requirements(client: TestClient, auth_headers: dict):
    """Material requirements should show availability."""
    data = _setup_production_data(client, auth_headers, "6")
    order = client.post(
        "/api/v1/production-orders",
        headers=auth_headers,
        json={
            "product_id": data["finished"]["id"],
            "formula_id": data["formula"]["id"],
            "planned_quantity": 100,
            "warehouse_id": data["warehouse"]["id"],
            "output_unit_id": data["unit"]["id"],
        },
    ).json()["data"]

    response = client.get(
        f"/api/v1/production-orders/{order['id']}/materials", headers=auth_headers
    )
    assert response.status_code == 200
    materials = response.json()["data"]
    assert len(materials) == 1
    assert "shortage_quantity" in materials[0]


def test_consume_materials_insufficient_stock(client: TestClient, auth_headers: dict):
    """Cannot consume more than available stock."""
    data = _setup_production_data(client, auth_headers, "7")
    order = client.post(
        "/api/v1/production-orders",
        headers=auth_headers,
        json={
            "product_id": data["finished"]["id"],
            "formula_id": data["formula"]["id"],
            "planned_quantity": 100,
            "warehouse_id": data["warehouse"]["id"],
            "output_unit_id": data["unit"]["id"],
        },
    ).json()["data"]

    client.post(f"/api/v1/production-orders/{order['id']}/approve", headers=auth_headers)
    client.post(f"/api/v1/production-orders/{order['id']}/start", headers=auth_headers)

    response = client.post(
        f"/api/v1/production-orders/{order['id']}/consume-materials",
        headers=auth_headers,
        json={
            "items": [
                {
                    "material_product_id": data["material"]["id"],
                    "quantity": 50,
                    "unit_id": data["material_unit"]["id"],
                }
            ]
        },
    )
    assert response.status_code == 422


def test_full_production_flow(client: TestClient, auth_headers: dict):
    """Complete full production: create, approve, start, consume, complete."""
    data = _setup_production_data(client, auth_headers, "8")

    # Receive material stock
    client.post(
        "/api/v1/stock-receipts",
        headers=auth_headers,
        json={
            "warehouse_id": data["warehouse"]["id"],
            "items": [
                {
                    "product_id": data["material"]["id"],
                    "quantity": 500,
                    "unit_id": data["material_unit"]["id"],
                }
            ],
        },
    )

    # Create order
    order = client.post(
        "/api/v1/production-orders",
        headers=auth_headers,
        json={
            "product_id": data["finished"]["id"],
            "formula_id": data["formula"]["id"],
            "planned_quantity": 100,
            "warehouse_id": data["warehouse"]["id"],
            "output_unit_id": data["unit"]["id"],
            "grn_number": "GRN-FLOW-008",
        },
    ).json()["data"]

    # Approve
    resp = client.post(
        f"/api/v1/production-orders/{order['id']}/approve", headers=auth_headers
    )
    assert resp.status_code == 200

    # Start
    resp = client.post(
        f"/api/v1/production-orders/{order['id']}/start", headers=auth_headers
    )
    assert resp.status_code == 200

    # Consume 50g
    resp = client.post(
        f"/api/v1/production-orders/{order['id']}/consume-materials",
        headers=auth_headers,
        json={
            "items": [
                {
                    "material_product_id": data["material"]["id"],
                    "quantity": 50,
                    "unit_id": data["material_unit"]["id"],
                }
            ]
        },
    )
    assert resp.status_code == 200, resp.text

    # Complete with 98 units output
    resp = client.post(
        f"/api/v1/production-orders/{order['id']}/complete",
        headers=auth_headers,
        json={
            "actual_quantity": 98,
            "waste_quantity": 2,
            "grn_number": "GRN-FLOW-008",
        },
    )
    assert resp.status_code == 200, resp.text
    final = resp.json()["data"]
    assert final["status"] == "completed"
    assert float(final["quantity_produced"]) == 98

    # Verify finished product in stock
    stock = client.get(
        f"/api/v1/warehouses/{data['warehouse']['id']}/stock", headers=auth_headers
    ).json()["data"]
    finished_stock = [s for s in stock if s["product_id"] == data["finished"]["id"]]
    assert len(finished_stock) == 1
    assert float(finished_stock[0]["quantity"]) == 98


def test_cannot_complete_draft_order(client: TestClient, auth_headers: dict):
    """Cannot complete a draft order."""
    data = _setup_production_data(client, auth_headers, "9")
    order = client.post(
        "/api/v1/production-orders",
        headers=auth_headers,
        json={
            "product_id": data["finished"]["id"],
            "formula_id": data["formula"]["id"],
            "planned_quantity": 100,
            "warehouse_id": data["warehouse"]["id"],
            "output_unit_id": data["unit"]["id"],
        },
    ).json()["data"]

    response = client.post(
        f"/api/v1/production-orders/{order['id']}/complete",
        headers=auth_headers,
        json={"actual_quantity": 100, "waste_quantity": 0},
    )
    assert response.status_code == 422


def test_cancel_draft_order(client: TestClient, auth_headers: dict):
    """Draft order can be cancelled."""
    data = _setup_production_data(client, auth_headers, "10")
    order = client.post(
        "/api/v1/production-orders",
        headers=auth_headers,
        json={
            "product_id": data["finished"]["id"],
            "formula_id": data["formula"]["id"],
            "planned_quantity": 100,
            "warehouse_id": data["warehouse"]["id"],
            "output_unit_id": data["unit"]["id"],
        },
    ).json()["data"]

    response = client.post(
        f"/api/v1/production-orders/{order['id']}/cancel", headers=auth_headers
    )
    assert response.status_code == 200

    check = client.get(
        f"/api/v1/production-orders/{order['id']}", headers=auth_headers
    )
    assert check.json()["data"]["status"] == "cancelled"


def test_cannot_cancel_completed_order(client: TestClient, auth_headers: dict):
    """Completed order cannot be cancelled."""
    data = _setup_production_data(client, auth_headers, "11")

    client.post(
        "/api/v1/stock-receipts",
        headers=auth_headers,
        json={
            "warehouse_id": data["warehouse"]["id"],
            "items": [
                {
                    "product_id": data["material"]["id"],
                    "quantity": 500,
                    "unit_id": data["material_unit"]["id"],
                }
            ],
        },
    )

    order = client.post(
        "/api/v1/production-orders",
        headers=auth_headers,
        json={
            "product_id": data["finished"]["id"],
            "formula_id": data["formula"]["id"],
            "planned_quantity": 100,
            "warehouse_id": data["warehouse"]["id"],
            "output_unit_id": data["unit"]["id"],
        },
    ).json()["data"]

    client.post(f"/api/v1/production-orders/{order['id']}/approve", headers=auth_headers)
    client.post(f"/api/v1/production-orders/{order['id']}/start", headers=auth_headers)
    client.post(
        f"/api/v1/production-orders/{order['id']}/consume-materials",
        headers=auth_headers,
        json={
            "items": [
                {
                    "material_product_id": data["material"]["id"],
                    "quantity": 50,
                    "unit_id": data["material_unit"]["id"],
                }
            ]
        },
    )
    client.post(
        f"/api/v1/production-orders/{order['id']}/complete",
        headers=auth_headers,
        json={"actual_quantity": 100, "waste_quantity": 0},
    )

    response = client.post(
        f"/api/v1/production-orders/{order['id']}/cancel", headers=auth_headers
    )
    assert response.status_code == 422
  
