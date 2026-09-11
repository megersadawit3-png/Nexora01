"""
Nexora Inventory Service
Business logic for warehouses, stock balances, and stock movements.
All stock-changing operations are atomic and use row-level locking.
"""

from decimal import Decimal
from typing import Optional

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from src.core.exceptions import (
    BusinessRuleError,
    DuplicateError,
    NotFoundError,
    ValidationError,
)
from src.models.inventory import StockBalance, StockMovement, Warehouse
from src.models.product import Product, Unit


class InventoryService:
    """Inventory management business logic."""

    # ==========================================
    # Warehouse
    # ==========================================

    @staticmethod
    def list_warehouses(
        db: Session,
        organization_id: str,
        search: Optional[str] = None,
        status: Optional[str] = None,
        branch_id: Optional[str] = None,
    ) -> list[Warehouse]:
        """List warehouses."""
        query = db.query(Warehouse).filter(
            Warehouse.organization_id == organization_id
        )
        if search:
            query = query.filter(
                or_(
                    Warehouse.name.ilike(f"%{search}%"),
                    Warehouse.code.ilike(f"%{search}%"),
                )
            )
        if status:
            query = query.filter(Warehouse.status == status)
        if branch_id:
            query = query.filter(Warehouse.branch_id == branch_id)
        return query.order_by(Warehouse.name.asc()).all()

    @staticmethod
    def get_warehouse(
        db: Session, warehouse_id: str, organization_id: str
    ) -> Warehouse:
        """Get warehouse by ID."""
        wh = (
            db.query(Warehouse)
            .filter(
                Warehouse.id == warehouse_id,
                Warehouse.organization_id == organization_id,
            )
            .first()
        )
        if not wh:
            raise NotFoundError("Warehouse")
        return wh

    @staticmethod
    def get_active_warehouse(
        db: Session, warehouse_id: str, organization_id: str
    ) -> Warehouse:
        """Get warehouse and ensure it is active."""
        wh = InventoryService.get_warehouse(db, warehouse_id, organization_id)
        if wh.status != "active":
            raise BusinessRuleError(
                code="WAREHOUSE_INACTIVE",
                message="Warehouse is not active",
            )
        return wh

    @staticmethod
    def create_warehouse(
        db: Session,
        organization_id: str,
        name: str,
        code: str,
        address: Optional[str] = None,
        branch_id: Optional[str] = None,
    ) -> Warehouse:
        """Create a new warehouse."""
        existing = (
            db.query(Warehouse)
            .filter(
                Warehouse.organization_id == organization_id,
                Warehouse.code == code,
            )
            .first()
        )
        if existing:
            raise DuplicateError("warehouse code")

        wh = Warehouse(
            organization_id=organization_id,
            branch_id=branch_id,
            name=name,
            code=code,
            address=address,
            status="active",
        )
        db.add(wh)
        db.commit()
        db.refresh(wh)
        return wh

    @staticmethod
    def update_warehouse(db: Session, wh: Warehouse, **updates) -> Warehouse:
        """Update warehouse fields."""
        allowed = {"name", "address", "branch_id", "status"}
        for field, value in updates.items():
            if field in allowed and value is not None:
                setattr(wh, field, value)
        db.commit()
        db.refresh(wh)
        return wh

    @staticmethod
    def deactivate_warehouse(db: Session, wh: Warehouse) -> Warehouse:
        """Deactivate warehouse (soft delete)."""
        wh.status = "inactive"
        db.commit()
        db.refresh(wh)
        return wh

    # ==========================================
    # Stock Balance
    # ==========================================

    @staticmethod
    def list_stock_balances(
        db: Session,
        organization_id: str,
        page: int = 1,
        page_size: int = 25,
        warehouse_id: Optional[str] = None,
        product_id: Optional[str] = None,
        search: Optional[str] = None,
    ) -> tuple[list[StockBalance], int]:
        """List stock balances with filters."""
        query = db.query(StockBalance).filter(
            StockBalance.organization_id == organization_id
        )
        if warehouse_id:
            query = query.filter(StockBalance.warehouse_id == warehouse_id)
        if product_id:
            query = query.filter(StockBalance.product_id == product_id)

        total = query.count()
        offset = (page - 1) * page_size
        balances = (
            query.order_by(StockBalance.updated_at.desc())
            .offset(offset)
            .limit(page_size)
            .all()
        )
        return balances, total

    @staticmethod
    def get_stock_balance(
        db: Session,
        organization_id: str,
        warehouse_id: str,
        product_id: str,
    ) -> Optional[StockBalance]:
        """Get stock balance for a product in a warehouse."""
        return (
            db.query(StockBalance)
            .filter(
                StockBalance.organization_id == organization_id,
                StockBalance.warehouse_id == warehouse_id,
                StockBalance.product_id == product_id,
            )
            .first()
        )

    @staticmethod
    def _get_or_create_balance(
        db: Session,
        organization_id: str,
        warehouse_id: str,
        product_id: str,
    ) -> StockBalance:
        """Get or create a stock balance record with row lock."""
        balance = (
            db.query(StockBalance)
            .filter(
                StockBalance.organization_id == organization_id,
                StockBalance.warehouse_id == warehouse_id,
                StockBalance.product_id == product_id,
            )
            .with_for_update()
            .first()
        )
        if not balance:
            balance = StockBalance(
                organization_id=organization_id,
                warehouse_id=warehouse_id,
                product_id=product_id,
                quantity=Decimal("0"),
                reserved_quantity=Decimal("0"),
            )
            db.add(balance)
            db.flush()
        return balance

    # ==========================================
    # Stock Movement
    # ==========================================

    @staticmethod
    def list_stock_movements(
        db: Session,
        organization_id: str,
        page: int = 1,
        page_size: int = 25,
        product_id: Optional[str] = None,
        warehouse_id: Optional[str] = None,
        movement_type: Optional[str] = None,
        reference_type: Optional[str] = None,
        reference_id: Optional[str] = None,
    ) -> tuple[list[StockMovement], int]:
        """List stock movements with filters."""
        query = db.query(StockMovement).filter(
            StockMovement.organization_id == organization_id
        )
        if product_id:
            query = query.filter(StockMovement.product_id == product_id)
        if warehouse_id:
            query = query.filter(StockMovement.warehouse_id == warehouse_id)
        if movement_type:
            query = query.filter(StockMovement.movement_type == movement_type)
        if reference_type:
            query = query.filter(StockMovement.reference_type == reference_type)
        if reference_id:
            query = query.filter(StockMovement.reference_id == reference_id)

        total = query.count()
        offset = (page - 1) * page_size
        movements = (
            query.order_by(StockMovement.created_at.desc())
            .offset(offset)
            .limit(page_size)
            .all()
        )
        return movements, total

    @staticmethod
    def get_stock_movement(
        db: Session, movement_id: str, organization_id: str
    ) -> StockMovement:
        """Get stock movement by ID."""
        mvt = (
            db.query(StockMovement)
            .filter(
                StockMovement.id == movement_id,
                StockMovement.organization_id == organization_id,
            )
            .first()
        )
        if not mvt:
            raise NotFoundError("StockMovement")
        return mvt

    # ==========================================
    # Core Stock Operations
    # ==========================================

    @staticmethod
    def _validate_product_and_unit(
        db: Session, product_id: str, unit_id: str, organization_id: str
    ) -> tuple[Product, Unit]:
        """Validate product and unit exist and are active."""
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

        return product, unit

    @staticmethod
    def _apply_movement(
        db: Session,
        organization_id: str,
        warehouse_id: str,
        product_id: str,
        unit_id: str,
        movement_type: str,
        quantity: Decimal,
        reference_type: Optional[str] = None,
        reference_id: Optional[str] = None,
        reference_number: Optional[str] = None,
        reason: Optional[str] = None,
        created_by: str = "",
        allow_negative: bool = False,
    ) -> StockMovement:
        """
        Core internal method: apply a stock movement and update balance atomically.
        Must be called inside a transaction by the caller.
        """
        if quantity == 0:
            raise ValidationError("Movement quantity cannot be zero")

        balance = InventoryService._get_or_create_balance(
            db, organization_id, warehouse_id, product_id
        )

        new_quantity = balance.quantity + quantity

        # Prevent negative stock unless explicitly allowed
        if new_quantity < 0 and not allow_negative:
            raise BusinessRuleError(
                code="INSUFFICIENT_STOCK",
                message=f"Insufficient stock. Available: {balance.quantity}, Requested: {abs(quantity)}",
                details={
                    "available": str(balance.quantity),
                    "requested": str(abs(quantity)),
                },
            )

        balance.quantity = new_quantity
        db.flush()

        movement = StockMovement(
            organization_id=organization_id,
            warehouse_id=warehouse_id,
            product_id=product_id,
            unit_id=unit_id,
            movement_type=movement_type,
            quantity=quantity,
            balance_after=new_quantity,
            reference_type=reference_type,
            reference_id=reference_id,
            reference_number=reference_number,
            reason=reason,
            created_by=created_by,
        )
        db.add(movement)
        db.flush()
        return movement

    # ==========================================
    # Stock Receipt
    # ==========================================

    @staticmethod
    def create_stock_receipt(
        db: Session,
        organization_id: str,
        warehouse_id: str,
        items: list[dict],
        reference_number: Optional[str] = None,
        reason: Optional[str] = None,
        created_by: str = "",
    ) -> list[StockMovement]:
        """
        Create a stock receipt (all items added atomically).
        """
        InventoryService.get_active_warehouse(db, warehouse_id, organization_id)

        if not items:
            raise ValidationError("Receipt must have at least one item")

        movements = []
        try:
            for item in items:
                product_id = item["product_id"]
                unit_id = item["unit_id"]
                quantity = Decimal(str(item["quantity"]))

                if quantity <= 0:
                    raise ValidationError("Receipt quantity must be greater than 0")

                InventoryService._validate_product_and_unit(
                    db, product_id, unit_id, organization_id
                )

                mvt = InventoryService._apply_movement(
                    db,
                    organization_id=organization_id,
                    warehouse_id=warehouse_id,
                    product_id=product_id,
                    unit_id=unit_id,
                    movement_type="receipt",
                    quantity=quantity,
                    reference_type="stock_receipt",
                    reference_number=reference_number,
                    reason=reason,
                    created_by=created_by,
                )
                movements.append(mvt)

            db.commit()
            for m in movements:
                db.refresh(m)
            return movements
        except Exception:
            db.rollback()
            raise

    # ==========================================
    # Stock Adjustment
    # ==========================================

    @staticmethod
    def create_stock_adjustment(
        db: Session,
        organization_id: str,
        warehouse_id: str,
        items: list[dict],
        reason: str,
        created_by: str = "",
    ) -> list[StockMovement]:
        """
        Create a stock adjustment (can be + or -).
        Negative adjustment cannot bring stock below zero.
        """
        InventoryService.get_active_warehouse(db, warehouse_id, organization_id)

        if not items:
            raise ValidationError("Adjustment must have at least one item")

        if not reason:
            raise ValidationError("Adjustment reason is required")

        movements = []
        try:
            for item in items:
                product_id = item["product_id"]
                unit_id = item["unit_id"]
                quantity = Decimal(str(item["quantity"]))

                if quantity == 0:
                    raise ValidationError("Adjustment quantity cannot be zero")

                InventoryService._validate_product_and_unit(
                    db, product_id, unit_id, organization_id
                )

                mvt = InventoryService._apply_movement(
                    db,
                    organization_id=organization_id,
                    warehouse_id=warehouse_id,
                    product_id=product_id,
                    unit_id=unit_id,
                    movement_type="adjustment",
                    quantity=quantity,
                    reference_type="stock_adjustment",
                    reason=reason,
                    created_by=created_by,
                )
                movements.append(mvt)

            db.commit()
            for m in movements:
                db.refresh(m)
            return movements
        except Exception:
            db.rollback()
            raise

    # ==========================================
    # Stock Transfer
    # ==========================================

    @staticmethod
    def create_stock_transfer(
        db: Session,
        organization_id: str,
        source_warehouse_id: str,
        destination_warehouse_id: str,
        items: list[dict],
        reason: Optional[str] = None,
        created_by: str = "",
    ) -> list[StockMovement]:
        """
        Transfer stock between warehouses.
        Creates OUT movement from source and IN movement to destination atomically.
        """
        if source_warehouse_id == destination_warehouse_id:
            raise ValidationError(
                "Source and destination warehouses must be different"
            )

        InventoryService.get_active_warehouse(
            db, source_warehouse_id, organization_id
        )
        InventoryService.get_active_warehouse(
            db, destination_warehouse_id, organization_id
        )

        if not items:
            raise ValidationError("Transfer must have at least one item")

        movements = []
        try:
            for item in items:
                product_id = item["product_id"]
                unit_id = item["unit_id"]
                quantity = Decimal(str(item["quantity"]))

                if quantity <= 0:
                    raise ValidationError("Transfer quantity must be greater than 0")

                InventoryService._validate_product_and_unit(
                    db, product_id, unit_id, organization_id
                )

                # OUT from source
                out_mvt = InventoryService._apply_movement(
                    db,
                    organization_id=organization_id,
                    warehouse_id=source_warehouse_id,
                    product_id=product_id,
                    unit_id=unit_id,
                    movement_type="transfer_out",
                    quantity=-quantity,
                    reference_type="stock_transfer",
                    reference_number=destination_warehouse_id,
                    reason=reason,
                    created_by=created_by,
                )
                movements.append(out_mvt)

                # IN to destination
                in_mvt = InventoryService._apply_movement(
                    db,
                    organization_id=organization_id,
                    warehouse_id=destination_warehouse_id,
                    product_id=product_id,
                    unit_id=unit_id,
                    movement_type="transfer_in",
                    quantity=quantity,
                    reference_type="stock_transfer",
                    reference_number=source_warehouse_id,
                    reason=reason,
                    created_by=created_by,
                )
                movements.append(in_mvt)

            db.commit()
            for m in movements:
                db.refresh(m)
            return movements
        except Exception:
            db.rollback()
            raise

    # ==========================================
    # Inventory Summary
    # ==========================================

    @staticmethod
    def get_inventory_summary(
        db: Session, organization_id: str
    ) -> dict:
        """Get inventory summary for dashboard."""
        total_products = (
            db.query(func.count(Product.id))
            .filter(
                Product.organization_id == organization_id,
                Product.status == "active",
            )
            .scalar()
            or 0
        )

        total_stock = (
            db.query(func.coalesce(func.sum(StockBalance.quantity), 0))
            .filter(StockBalance.organization_id == organization_id)
            .scalar()
            or Decimal("0")
        )

        warehouse_count = (
            db.query(func.count(Warehouse.id))
            .filter(
                Warehouse.organization_id == organization_id,
                Warehouse.status == "active",
            )
            .scalar()
            or 0
        )

        # Count balances with quantity <= reorder level
        low_stock = (
            db.query(func.count(StockBalance.id))
            .join(Product, Product.id == StockBalance.product_id)
            .filter(
                StockBalance.organization_id == organization_id,
                Product.reorder_level.isnot(None),
                StockBalance.quantity <= Product.reorder_level,
                StockBalance.quantity > 0,
            )
            .scalar()
            or 0
        )

        out_of_stock = (
            db.query(func.count(StockBalance.id))
            .filter(
                StockBalance.organization_id == organization_id,
                StockBalance.quantity <= 0,
            )
            .scalar()
            or 0
        )

        return {
            "total_products": total_products,
            "total_stock_quantity": total_stock,
            "warehouse_count": warehouse_count,
            "low_stock_count": low_stock,
            "out_of_stock_count": out_of_stock,
        }


inventory_service = InventoryService()

