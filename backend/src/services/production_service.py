"""
Nexora Production Service
Business logic for production orders, material consumption, and completion.
All stock-changing operations are atomic.
"""

import random
import string
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy.orm import Session

from src.core.exceptions import (
    BusinessRuleError,
    NotFoundError,
    ValidationError,
)
from src.models.inventory import StockBalance
from src.models.production import ProductionMaterial, ProductionOrder
from src.models.product import Product, ProductFormula
from src.services.inventory_service import inventory_service
from src.services.product_service import product_service


def generate_order_number() -> str:
    """Generate a human-readable production order number."""
    year = datetime.now(timezone.utc).year
    suffix = "".join(random.choices(string.digits, k=6))
    return f"PROD-{year}-{suffix}"


class ProductionService:
    """Production management business logic."""

    # ==========================================
    # List & Get
    # ==========================================

    @staticmethod
    def list_orders(
        db: Session,
        organization_id: str,
        page: int = 1,
        page_size: int = 25,
        status: Optional[str] = None,
        product_id: Optional[str] = None,
        warehouse_id: Optional[str] = None,
        grn_number: Optional[str] = None,
    ) -> tuple[list[ProductionOrder], int]:
        """List production orders with filters."""
        query = db.query(ProductionOrder).filter(
            ProductionOrder.organization_id == organization_id
        )

        if status:
            query = query.filter(ProductionOrder.status == status)
        if product_id:
            query = query.filter(ProductionOrder.product_id == product_id)
        if warehouse_id:
            query = query.filter(ProductionOrder.warehouse_id == warehouse_id)
        if grn_number:
            query = query.filter(ProductionOrder.grn_number == grn_number)

        total = query.count()
        offset = (page - 1) * page_size
        orders = (
            query.order_by(ProductionOrder.created_at.desc())
            .offset(offset)
            .limit(page_size)
            .all()
        )
        return orders, total

    @staticmethod
    def get_order(
        db: Session, order_id: str, organization_id: str
    ) -> ProductionOrder:
        """Get production order by ID."""
        order = (
            db.query(ProductionOrder)
            .filter(
                ProductionOrder.id == order_id,
                ProductionOrder.organization_id == organization_id,
            )
            .first()
        )
        if not order:
            raise NotFoundError("ProductionOrder")
        return order

    @staticmethod
    def get_order_materials(
        db: Session, order_id: str
    ) -> list[ProductionMaterial]:
        """Get materials for a production order."""
        return (
            db.query(ProductionMaterial)
            .filter(ProductionMaterial.production_order_id == order_id)
            .all()
        )

    # ==========================================
    # Create
    # ==========================================

    @staticmethod
    def create_order(
        db: Session,
        organization_id: str,
        product_id: str,
        formula_id: str,
        planned_quantity: Decimal,
        warehouse_id: str,
        output_unit_id: str,
        grn_number: Optional[str] = None,
        notes: Optional[str] = None,
        created_by: str = "",
    ) -> ProductionOrder:
        """
        Create a new production order.
        Validates product, formula, and calculates required materials.
        Formula is locked at creation time (snapshot reference).
        """
        if planned_quantity <= 0:
            raise ValidationError("Planned quantity must be greater than 0")

        # Validate product
        product = product_service.get_product(db, product_id, organization_id)
        if product.status != "active":
            raise BusinessRuleError(
                code="PRODUCT_INACTIVE",
                message="Product is not active",
            )
        if product.product_type not in ("finished", "both"):
            raise ValidationError(
                "Only finished products can have production orders"
            )

        # Validate formula
        formula = product_service.get_formula(db, formula_id, organization_id)
        if formula.product_id != product_id:
            raise BusinessRuleError(
                code="FORMULA_MISMATCH",
                message="Formula does not belong to the selected product",
            )
        if formula.status != "active":
            raise BusinessRuleError(
                code="FORMULA_NOT_ACTIVE",
                message="Formula must be active to create production order",
            )

        # Validate warehouse
        inventory_service.get_active_warehouse(db, warehouse_id, organization_id)

        # Validate GRN uniqueness (if provided)
        if grn_number:
            existing = (
                db.query(ProductionOrder)
                .filter(
                    ProductionOrder.organization_id == organization_id,
                    ProductionOrder.grn_number == grn_number,
                )
                .first()
            )
            if existing:
                raise BusinessRuleError(
                    code="DUPLICATE_GRN",
                    message=f"GRN number '{grn_number}' already exists",
                )

        # Generate order number
        order_number = generate_order_number()
        while (
            db.query(ProductionOrder)
            .filter(ProductionOrder.order_number == order_number)
            .first()
        ):
            order_number = generate_order_number()

        # Create order
        order = ProductionOrder(
            organization_id=organization_id,
            product_id=product_id,
            formula_id=formula_id,
            warehouse_id=warehouse_id,
            output_unit_id=output_unit_id,
            order_number=order_number,
            grn_number=grn_number,
            quantity_planned=planned_quantity,
            quantity_produced=Decimal("0"),
            quantity_waste=Decimal("0"),
            status="draft",
            notes=notes,
            created_by=created_by,
        )
        db.add(order)
        db.flush()

        # Calculate and create material requirements (snapshot)
        formula_items = product_service.get_formula_items(db, formula_id)
        if not formula_items:
            raise ValidationError("Formula has no materials")

        scale_factor = planned_quantity / formula.output_quantity

        for item in formula_items:
            planned_material_qty = item.quantity_per_output * scale_factor

            db.add(
                ProductionMaterial(
                    production_order_id=order.id,
                    material_product_id=item.material_product_id,
                    unit_id=item.unit_id,
                    planned_quantity=planned_material_qty,
                    consumed_quantity=Decimal("0"),
                )
            )

        db.commit()
        db.refresh(order)
        return order

    # ==========================================
    # Material Requirements
    # ==========================================

    @staticmethod
    def get_material_requirements(
        db: Session, order: ProductionOrder
    ) -> list[dict]:
        """
        Calculate material requirements and availability for a production order.
        """
        materials = ProductionService.get_order_materials(db, order.id)
        results = []

        for material in materials:
            # Get product name and unit symbol
            product = (
                db.query(Product)
                .filter(Product.id == material.material_product_id)
                .first()
            )
            unit_symbol = ""
            if product and product.unit:
                unit_symbol = product.unit.symbol

            # Get available stock in the production warehouse
            balance = (
                db.query(StockBalance)
                .filter(
                    StockBalance.organization_id == order.organization_id,
                    StockBalance.warehouse_id == order.warehouse_id,
                    StockBalance.product_id == material.material_product_id,
                )
                .first()
            )
            available = balance.quantity if balance else Decimal("0")

            remaining_required = (
                material.planned_quantity - material.consumed_quantity
            )
            shortage = max(Decimal("0"), remaining_required - available)

            results.append(
                {
                    "material_product_id": material.material_product_id,
                    "material_name": product.name if product else "Unknown",
                    "unit_id": material.unit_id,
                    "unit_symbol": unit_symbol,
                    "required_quantity": material.planned_quantity,
                    "available_quantity": available,
                    "shortage_quantity": shortage,
                }
            )

        return results

    # ==========================================
    # Approve
    # ==========================================

    @staticmethod
    def approve_order(
        db: Session, order: ProductionOrder, approved_by: str
    ) -> ProductionOrder:
        """Approve a draft production order."""
        if order.status != "draft":
            raise BusinessRuleError(
                code="INVALID_PRODUCTION_STATUS",
                message=f"Cannot approve order with status '{order.status}'",
            )

        order.status = "approved"
        order.approved_by = approved_by
        order.approved_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(order)
        return order

    # ==========================================
    # Start
    # ==========================================

    @staticmethod
    def start_order(
        db: Session, order: ProductionOrder
    ) -> ProductionOrder:
        """Start production (approved -> in_production)."""
        if order.status != "approved":
            raise BusinessRuleError(
                code="INVALID_PRODUCTION_STATUS",
                message=f"Cannot start order with status '{order.status}'",
            )

        order.status = "in_production"
        order.started_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(order)
        return order

    # ==========================================
    # Consume Materials
    # ==========================================

    @staticmethod
    def consume_materials(
        db: Session,
        order: ProductionOrder,
        items: list[dict],
        created_by: str = "",
    ) -> ProductionOrder:
        """
        Consume materials for a production order.
        Deducts stock from the production warehouse atomically.
        """
        if order.status != "in_production":
            raise BusinessRuleError(
                code="INVALID_PRODUCTION_STATUS",
                message="Materials can only be consumed while production is in progress",
            )

        if not items:
            raise ValidationError("At least one material must be consumed")

        # Get current materials
        materials = {
            m.material_product_id: m
            for m in ProductionService.get_order_materials(db, order.id)
        }

        try:
            for item in items:
                material_product_id = item["material_product_id"]
                unit_id = item["unit_id"]
                quantity = Decimal(str(item["quantity"]))

                if quantity <= 0:
                    raise ValidationError(
                        "Consumed quantity must be greater than 0"
                    )

                material = materials.get(material_product_id)
                if not material:
                    raise BusinessRuleError(
                        code="MATERIAL_NOT_IN_FORMULA",
                        message=f"Material '{material_product_id}' is not in this order",
                    )

                remaining = material.planned_quantity - material.consumed_quantity
                if quantity > remaining + Decimal("0.000001"):
                    raise BusinessRuleError(
                        code="INVALID_PRODUCTION_QUANTITY",
                        message=(
                            f"Cannot consume {quantity} - only {remaining} remaining"
                        ),
                    )

                # Deduct from stock (atomic)
                inventory_service._apply_movement(
                    db,
                    organization_id=order.organization_id,
                    warehouse_id=order.warehouse_id,
                    product_id=material_product_id,
                    unit_id=unit_id,
                    movement_type="production_out",
                    quantity=-quantity,
                    reference_type="production_order",
                    reference_id=order.id,
                    reference_number=order.order_number,
                    reason=f"Material consumption for {order.order_number}",
                    created_by=created_by,
                )

                material.consumed_quantity += quantity

            db.commit()
            db.refresh(order)
            return order
        except Exception:
            db.rollback()
            raise

    # ==========================================
    # Complete
    # ==========================================

    @staticmethod
    def complete_order(
        db: Session,
        order: ProductionOrder,
        actual_quantity: Decimal,
        waste_quantity: Decimal,
        grn_number: Optional[str],
        completed_by: str,
        notes: Optional[str] = None,
    ) -> ProductionOrder:
        """
        Complete a production order.
        Adds finished product to stock atomically.
        """
        if order.status != "in_production":
            raise BusinessRuleError(
                code="INVALID_PRODUCTION_STATUS",
                message=f"Cannot complete order with status '{order.status}'",
            )

        if actual_quantity <= 0:
            raise ValidationError("Actual quantity must be greater than 0")

        if waste_quantity < 0:
            raise ValidationError("Waste quantity cannot be negative")

        # Update GRN if provided
        if grn_number:
            existing = (
                db.query(ProductionOrder)
                .filter(
                    ProductionOrder.organization_id == order.organization_id,
                    ProductionOrder.grn_number == grn_number,
                    ProductionOrder.id != order.id,
                )
                .first()
            )
            if existing:
                raise BusinessRuleError(
                    code="DUPLICATE_GRN",
                    message=f"GRN number '{grn_number}' already exists",
                )
            order.grn_number = grn_number

        try:
            # Add finished product to stock
            inventory_service._apply_movement(
                db,
                organization_id=order.organization_id,
                warehouse_id=order.warehouse_id,
                product_id=order.product_id,
                unit_id=order.output_unit_id,
                movement_type="production_in",
                quantity=actual_quantity,
                reference_type="production_order",
                reference_id=order.id,
                reference_number=order.order_number,
                reason=f"Production completion for {order.order_number}",
                created_by=completed_by,
            )

            # Update order
            order.quantity_produced = actual_quantity
            order.quantity_waste = waste_quantity
            order.status = "completed"
            order.completed_by = completed_by
            order.completed_at = datetime.now(timezone.utc)
            if notes:
                order.notes = (order.notes or "") + f"\n\nCompletion notes: {notes}"

            db.commit()
            db.refresh(order)
            return order
        except Exception:
            db.rollback()
            raise

    # ==========================================
    # Cancel
    # ==========================================

    @staticmethod
    def cancel_order(
        db: Session, order: ProductionOrder
    ) -> ProductionOrder:
        """
        Cancel a production order.
        Only allowed for draft or approved orders (before any stock change).
        """
        if order.status in ("completed",):
            raise BusinessRuleError(
                code="INVALID_PRODUCTION_STATUS",
                message="Cannot cancel a completed order",
            )

        if order.status == "in_production":
            raise BusinessRuleError(
                code="INVALID_PRODUCTION_STATUS",
                message=(
                    "Cannot cancel an in-progress order. "
                    "Reverse consumed materials first."
                ),
            )

        order.status = "cancelled"
        db.commit()
        db.refresh(order)
        return order

    # ==========================================
    # Update (draft only)
    # ==========================================

    @staticmethod
    def update_order(
        db: Session,
        order: ProductionOrder,
        organization_id: str,
        **updates,
    ) -> ProductionOrder:
        """Update a production order (draft status only)."""
        if order.status != "draft":
            raise BusinessRuleError(
                code="INVALID_PRODUCTION_STATUS",
                message="Only draft orders can be edited",
            )

        # Handle planned quantity change (recalculate materials)
        new_qty = updates.get("planned_quantity")
        if new_qty is not None and new_qty != order.quantity_planned:
            if new_qty <= 0:
                raise ValidationError("Planned quantity must be greater than 0")

            formula = product_service.get_formula(
                db, order.formula_id, organization_id
            )
            formula_items = product_service.get_formula_items(db, order.formula_id)
            scale_factor = new_qty / formula.output_quantity

            # Update material planned quantities
            materials = ProductionService.get_order_materials(db, order.id)
            for material in materials:
                formula_item = next(
                    (
                        fi
                        for fi in formula_items
                        if fi.material_product_id == material.material_product_id
                    ),
                    None,
                )
                if formula_item:
                    material.planned_quantity = (
                        formula_item.quantity_per_output * scale_factor
                    )

            order.quantity_planned = new_qty

        # Handle warehouse change
        new_wh = updates.get("warehouse_id")
        if new_wh and new_wh != order.warehouse_id:
            inventory_service.get_active_warehouse(db, new_wh, organization_id)
            order.warehouse_id = new_wh

        # Handle GRN
        new_grn = updates.get("grn_number")
        if new_grn and new_grn != order.grn_number:
            existing = (
                db.query(ProductionOrder)
                .filter(
                    ProductionOrder.organization_id == organization_id,
                    ProductionOrder.grn_number == new_grn,
                    ProductionOrder.id != order.id,
                )
                .first()
            )
            if existing:
                raise BusinessRuleError(
                    code="DUPLICATE_GRN",
                    message=f"GRN number '{new_grn}' already exists",
                )
            order.grn_number = new_grn

        if "notes" in updates and updates["notes"] is not None:
            order.notes = updates["notes"]

        db.commit()
        db.refresh(order)
        return order


production_service = ProductionService()
