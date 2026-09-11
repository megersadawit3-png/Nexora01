"""
Nexora Sales Service
Business logic for customers, sales orders, and sales completion.
All stock-changing operations are atomic.
"""

import random
import string
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session

from src.core.exceptions import (
    BusinessRuleError,
    DuplicateError,
    NotFoundError,
    ValidationError,
)
from src.models.product import Product, Unit
from src.models.sales import Customer, SalesOrder, SalesOrderItem
from src.services.inventory_service import inventory_service


def generate_order_number() -> str:
    """Generate a human-readable sales order number."""
    year = datetime.now(timezone.utc).year
    suffix = "".join(random.choices(string.digits, k=6))
    return f"SO-{year}-{suffix}"


class SalesService:
    """Sales management business logic."""

    # ==========================================
    # Customer
    # ==========================================

    @staticmethod
    def list_customers(
        db: Session,
        organization_id: str,
        page: int = 1,
        page_size: int = 25,
        search: Optional[str] = None,
        status: Optional[str] = None,
    ) -> tuple[list[Customer], int]:
        """List customers with filters."""
        query = db.query(Customer).filter(
            Customer.organization_id == organization_id
        )
        if search:
            search_pattern = f"%{search}%"
            query = query.filter(
                or_(
                    Customer.code.ilike(search_pattern),
                    Customer.name.ilike(search_pattern),
                    Customer.phone.ilike(search_pattern),
                )
            )
        if status:
            query = query.filter(Customer.status == status)

        total = query.count()
        offset = (page - 1) * page_size
        customers = (
            query.order_by(Customer.name.asc())
            .offset(offset)
            .limit(page_size)
            .all()
        )
        return customers, total

    @staticmethod
    def get_customer(
        db: Session, customer_id: str, organization_id: str
    ) -> Customer:
        """Get customer by ID."""
        customer = (
            db.query(Customer)
            .filter(
                Customer.id == customer_id,
                Customer.organization_id == organization_id,
            )
            .first()
        )
        if not customer:
            raise NotFoundError("Customer")
        return customer

    @staticmethod
    def create_customer(
        db: Session,
        organization_id: str,
        code: str,
        name: str,
        contact_person: Optional[str] = None,
        phone: Optional[str] = None,
        email: Optional[str] = None,
        address: Optional[str] = None,
        tax_id: Optional[str] = None,
        credit_limit: Decimal = Decimal("0"),
        payment_terms: Optional[str] = None,
    ) -> Customer:
        """Create a new customer."""
        existing = (
            db.query(Customer)
            .filter(
                Customer.organization_id == organization_id,
                Customer.code == code,
            )
            .first()
        )
        if existing:
            raise DuplicateError("customer code")

        customer = Customer(
            organization_id=organization_id,
            code=code,
            name=name,
            contact_person=contact_person,
            phone=phone,
            email=email,
            address=address,
            tax_id=tax_id,
            credit_limit=credit_limit,
            payment_terms=payment_terms,
            status="active",
        )
        db.add(customer)
        db.commit()
        db.refresh(customer)
        return customer

    @staticmethod
    def update_customer(db: Session, customer: Customer, **updates) -> Customer:
        """Update customer fields."""
        allowed = {
            "name", "contact_person", "phone", "email",
            "address", "tax_id", "credit_limit", "payment_terms", "status",
        }
        for field, value in updates.items():
            if field in allowed and value is not None:
                setattr(customer, field, value)
        db.commit()
        db.refresh(customer)
        return customer

    @staticmethod
    def deactivate_customer(db: Session, customer: Customer) -> Customer:
        """Deactivate customer (soft delete)."""
        customer.status = "inactive"
        db.commit()
        db.refresh(customer)
        return customer

    # ==========================================
    # Sales Orders
    # ==========================================

    @staticmethod
    def list_orders(
        db: Session,
        organization_id: str,
        page: int = 1,
        page_size: int = 25,
        status: Optional[str] = None,
        customer_id: Optional[str] = None,
        warehouse_id: Optional[str] = None,
    ) -> tuple[list[SalesOrder], int]:
        """List sales orders with filters."""
        query = db.query(SalesOrder).filter(
            SalesOrder.organization_id == organization_id
        )
        if status:
            query = query.filter(SalesOrder.status == status)
        if customer_id:
            query = query.filter(SalesOrder.customer_id == customer_id)
        if warehouse_id:
            query = query.filter(SalesOrder.warehouse_id == warehouse_id)

        total = query.count()
        offset = (page - 1) * page_size
        orders = (
            query.order_by(SalesOrder.created_at.desc())
            .offset(offset)
            .limit(page_size)
            .all()
        )
        return orders, total

    @staticmethod
    def get_order(
        db: Session, order_id: str, organization_id: str
    ) -> SalesOrder:
        """Get sales order by ID."""
        order = (
            db.query(SalesOrder)
            .filter(
                SalesOrder.id == order_id,
                SalesOrder.organization_id == organization_id,
            )
            .first()
        )
        if not order:
            raise NotFoundError("SalesOrder")
        return order

    @staticmethod
    def get_order_items(
        db: Session, order_id: str
    ) -> list[SalesOrderItem]:
        """Get items for a sales order."""
        return (
            db.query(SalesOrderItem)
            .filter(SalesOrderItem.sales_order_id == order_id)
            .all()
        )

    @staticmethod
    def create_order(
        db: Session,
        organization_id: str,
        warehouse_id: str,
        items: list[dict],
        customer_id: Optional[str] = None,
        discount: Decimal = Decimal("0"),
        tax: Decimal = Decimal("0"),
        notes: Optional[str] = None,
        created_by: str = "",
    ) -> SalesOrder:
        """Create a new sales order (draft)."""
        if not items:
            raise ValidationError("Sales order must have at least one item")

        if discount < 0:
            raise ValidationError("Discount cannot be negative")
        if tax < 0:
            raise ValidationError("Tax cannot be negative")

        # Validate customer
        if customer_id:
            customer = SalesService.get_customer(db, customer_id, organization_id)
            if customer.status != "active":
                raise BusinessRuleError(
                    code="CUSTOMER_INACTIVE",
                    message="Customer is not active",
                )

        # Validate warehouse
        inventory_service.get_active_warehouse(db, warehouse_id, organization_id)

        # Generate order number
        order_number = generate_order_number()
        while (
            db.query(SalesOrder)
            .filter(SalesOrder.order_number == order_number)
            .first()
        ):
            order_number = generate_order_number()

        # Create order (subtotal calculated later)
        order = SalesOrder(
            organization_id=organization_id,
            customer_id=customer_id,
            warehouse_id=warehouse_id,
            order_number=order_number,
            status="draft",
            subtotal=Decimal("0"),
            discount=discount,
            tax=tax,
            total_amount=Decimal("0"),
            notes=notes,
            created_by=created_by,
        )
        db.add(order)
        db.flush()

        # Create items and calculate totals
        subtotal = Decimal("0")
        for item in items:
            product_id = item["product_id"]
            unit_id = item["unit_id"]
            quantity = Decimal(str(item["quantity"]))
            unit_price = Decimal(str(item["unit_price"]))

            if quantity <= 0:
                raise ValidationError("Item quantity must be greater than 0")
            if unit_price < 0:
                raise ValidationError("Item price cannot be negative")

            # Validate product
            product = (
                db.query(Product)
                .filter(
                    Product.id == product_id,
                    Product.organization_id == organization_id,
                )
                .first()
            )
            if not product:
                raise NotFoundError("Product")
            if product.status != "active":
                raise BusinessRuleError(
                    code="PRODUCT_INACTIVE",
                    message=f"Product '{product.name}' is not active",
                )
            if product.product_type not in ("finished", "both"):
                raise ValidationError(
                    f"Product '{product.name}' cannot be sold"
                )

            # Validate unit
            unit = (
                db.query(Unit)
                .filter(
                    Unit.id == unit_id,
                    Unit.organization_id == organization_id,
                )
                .first()
            )
            if not unit:
                raise NotFoundError("Unit")

            line_total = quantity * unit_price
            subtotal += line_total

            db.add(
                SalesOrderItem(
                    sales_order_id=order.id,
                    product_id=product_id,
                    unit_id=unit_id,
                    quantity=quantity,
                    unit_price=unit_price,
                    line_total=line_total,
                )
            )

        total = subtotal - discount + tax

        order.subtotal = subtotal
        order.total_amount = total

        db.commit()
        db.refresh(order)
        return order

    @staticmethod
    def update_order(
        db: Session,
        order: SalesOrder,
        organization_id: str,
        **updates,
    ) -> SalesOrder:
        """Update a sales order (draft only)."""
        if order.status != "draft":
            raise BusinessRuleError(
                code="INVALID_SALES_STATUS",
                message="Only draft orders can be edited",
            )

        # Handle customer change
        new_customer_id = updates.get("customer_id")
        if new_customer_id and new_customer_id != order.customer_id:
            SalesService.get_customer(db, new_customer_id, organization_id)
            order.customer_id = new_customer_id

        # Handle warehouse change
        new_wh = updates.get("warehouse_id")
        if new_wh and new_wh != order.warehouse_id:
            inventory_service.get_active_warehouse(db, new_wh, organization_id)
            order.warehouse_id = new_wh

        # Handle discount / tax changes
        if "discount" in updates and updates["discount"] is not None:
            if updates["discount"] < 0:
                raise ValidationError("Discount cannot be negative")
            order.discount = updates["discount"]

        if "tax" in updates and updates["tax"] is not None:
            if updates["tax"] < 0:
                raise ValidationError("Tax cannot be negative")
            order.tax = updates["tax"]

        if "notes" in updates and updates["notes"] is not None:
            order.notes = updates["notes"]

        # Recalculate total
        order.total_amount = order.subtotal - order.discount + order.tax

        db.commit()
        db.refresh(order)
        return order

    # ==========================================
    # Stock Validation
    # ==========================================

    @staticmethod
    def validate_stock_availability(
        db: Session, order: SalesOrder
    ) -> list[dict]:
        """
        Validate stock availability for a sales order.
        Returns list of items with shortage info.
        """
        items = SalesService.get_order_items(db, order.id)
        results = []

        for item in items:
            balance = (
                db.query(StockBalance)
                .filter(
                    StockBalance.organization_id == order.organization_id,
                    StockBalance.warehouse_id == order.warehouse_id,
                    StockBalance.product_id == item.product_id,
                )
                .first()
            )
            available = balance.quantity if balance else Decimal("0")
            shortage = max(Decimal("0"), item.quantity - available)

            results.append(
                {
                    "product_id": item.product_id,
                    "required": item.quantity,
                    "available": available,
                    "shortage": shortage,
                }
            )

        return results

    # ==========================================
    # Confirm
    # ==========================================

    @staticmethod
    def confirm_order(
        db: Session, order: SalesOrder, confirmed_by: str
    ) -> SalesOrder:
        """Confirm a sales order (validates stock availability)."""
        if order.status != "draft":
            raise BusinessRuleError(
                code="INVALID_SALES_STATUS",
                message=f"Cannot confirm order with status '{order.status}'",
            )

        # Validate stock
        shortages = SalesService.validate_stock_availability(db, order)
        insufficient = [s for s in shortages if s["shortage"] > 0]

        if insufficient:
            raise BusinessRuleError(
                code="INSUFFICIENT_STOCK",
                message="Insufficient stock for one or more items",
                details={"items": [
                    {
                        "product_id": str(s["product_id"]),
                        "required": str(s["required"]),
                        "available": str(s["available"]),
                    }
                    for s in insufficient
                ]},
            )

        order.status = "confirmed"
        order.confirmed_by = confirmed_by
        order.confirmed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(order)
        return order

    # ==========================================
    # Complete
    # ==========================================

    @staticmethod
    def complete_order(
        db: Session, order: SalesOrder, completed_by: str
    ) -> SalesOrder:
        """
        Complete a sales order (deducts stock atomically).
        """
        if order.status != "confirmed":
            raise BusinessRuleError(
                code="INVALID_SALES_STATUS",
                message=f"Cannot complete order with status '{order.status}'",
            )

        items = SalesService.get_order_items(db, order.id)

        try:
            # Deduct stock for each item
            for item in items:
                inventory_service._apply_movement(
                    db,
                    organization_id=order.organization_id,
                    warehouse_id=order.warehouse_id,
                    product_id=item.product_id,
                    unit_id=item.unit_id,
                    movement_type="sale",
                    quantity=-item.quantity,
                    reference_type="sales_order",
                    reference_id=order.id,
                    reference_number=order.order_number,
                    reason=f"Sales completion for {order.order_number}",
                    created_by=completed_by,
                )

            order.status = "completed"
            order.completed_by = completed_by
            order.completed_at = datetime.now(timezone.utc)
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
    def cancel_order(db: Session, order: SalesOrder) -> SalesOrder:
        """Cancel a sales order (draft or confirmed only)."""
        if order.status == "completed":
            raise BusinessRuleError(
                code="INVALID_SALES_STATUS",
                message="Cannot cancel a completed sales order",
            )

        if order.status == "cancelled":
            raise BusinessRuleError(
                code="INVALID_SALES_STATUS",
                message="Order is already cancelled",
            )

        order.status = "cancelled"
        db.commit()
        db.refresh(order)
        return order


# Import for shortage check
from src.models.inventory import StockBalance  # noqa: E402

sales_service = SalesService()
