"""
Nexora Inventory API Endpoints
Warehouses, Stock Balances, Stock Movements.
"""

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from src.api.dependencies import require_permission
from src.core.database import get_db
from src.models.user import User
from src.schemas.common import (
    MessageResponse,
    PaginatedResponse,
    PaginationMeta,
    SuccessResponse,
)
from src.schemas.inventory import (
    InventorySummary,
    StockAdjustmentCreate,
    StockBalanceResponse,
    StockMovementResponse,
    StockReceiptCreate,
    StockTransferCreate,
    WarehouseCreate,
    WarehouseResponse,
    WarehouseUpdate,
)
from src.services.inventory_service import inventory_service

router = APIRouter(tags=["Inventory"])


# ==========================================
# Warehouses
# ==========================================

@router.get(
    "/warehouses",
    response_model=SuccessResponse[list[WarehouseResponse]],
    summary="List warehouses",
)
def list_warehouses(
    search: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    branch_id: Optional[str] = None,
    current_user: User = Depends(require_permission("warehouses.read")),
    db: Session = Depends(get_db),
):
    """List warehouses in the organization."""
    warehouses = inventory_service.list_warehouses(
        db,
        organization_id=current_user.organization_id,
        search=search,
        status=status_filter,
        branch_id=branch_id,
    )
    return SuccessResponse(
        data=[WarehouseResponse.model_validate(w) for w in warehouses]
    )


@router.post(
    "/warehouses",
    response_model=SuccessResponse[WarehouseResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create warehouse",
)
def create_warehouse(
    payload: WarehouseCreate,
    current_user: User = Depends(require_permission("warehouses.manage")),
    db: Session = Depends(get_db),
):
    """Create a new warehouse."""
    wh = inventory_service.create_warehouse(
        db,
        organization_id=current_user.organization_id,
        name=payload.name,
        code=payload.code,
        address=payload.address,
        branch_id=payload.branch_id,
    )
    return SuccessResponse(data=WarehouseResponse.model_validate(wh))


@router.get(
    "/warehouses/{warehouse_id}",
    response_model=SuccessResponse[WarehouseResponse],
    summary="Get warehouse",
)
def get_warehouse(
    warehouse_id: str,
    current_user: User = Depends(require_permission("warehouses.read")),
    db: Session = Depends(get_db),
):
    """Get warehouse by ID."""
    wh = inventory_service.get_warehouse(
        db, warehouse_id, current_user.organization_id
    )
    return SuccessResponse(data=WarehouseResponse.model_validate(wh))


@router.patch(
    "/warehouses/{warehouse_id}",
    response_model=SuccessResponse[WarehouseResponse],
    summary="Update warehouse",
)
def update_warehouse(
    warehouse_id: str,
    payload: WarehouseUpdate,
    current_user: User = Depends(require_permission("warehouses.manage")),
    db: Session = Depends(get_db),
):
    """Update warehouse details."""
    wh = inventory_service.get_warehouse(
        db, warehouse_id, current_user.organization_id
    )
    updates = payload.model_dump(exclude_unset=True)
    wh = inventory_service.update_warehouse(db, wh, **updates)
    return SuccessResponse(data=WarehouseResponse.model_validate(wh))


@router.delete(
    "/warehouses/{warehouse_id}",
    response_model=MessageResponse,
    summary="Deactivate warehouse",
)
def deactivate_warehouse(
    warehouse_id: str,
    current_user: User = Depends(require_permission("warehouses.manage")),
    db: Session = Depends(get_db),
):
    """Deactivate warehouse."""
    wh = inventory_service.get_warehouse(
        db, warehouse_id, current_user.organization_id
    )
    inventory_service.deactivate_warehouse(db, wh)
    return MessageResponse(message="Warehouse deactivated successfully")


# ==========================================
# Stock Balance
# ==========================================

@router.get(
    "/stock",
    response_model=PaginatedResponse[StockBalanceResponse],
    summary="List stock balances",
)
def list_stock_balances(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    warehouse_id: Optional[str] = None,
    product_id: Optional[str] = None,
    current_user: User = Depends(require_permission("inventory.read")),
    db: Session = Depends(get_db),
):
    """List stock balances with filters."""
    balances, total = inventory_service.list_stock_balances(
        db,
        organization_id=current_user.organization_id,
        page=page,
        page_size=page_size,
        warehouse_id=warehouse_id,
        product_id=product_id,
    )
    total_pages = (total + page_size - 1) // page_size

    return PaginatedResponse(
        data=[StockBalanceResponse.model_validate(b) for b in balances],
        meta=PaginationMeta(
            page=page,
            page_size=page_size,
            total=total,
            total_pages=total_pages,
        ),
    )


@router.get(
    "/warehouses/{warehouse_id}/stock",
    response_model=PaginatedResponse[StockBalanceResponse],
    summary="List warehouse stock",
)
def list_warehouse_stock(
    warehouse_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    current_user: User = Depends(require_permission("inventory.read")),
    db: Session = Depends(get_db),
):
    """List stock balances in a specific warehouse."""
    inventory_service.get_warehouse(
        db, warehouse_id, current_user.organization_id
    )

    balances, total = inventory_service.list_stock_balances(
        db,
        organization_id=current_user.organization_id,
        page=page,
        page_size=page_size,
        warehouse_id=warehouse_id,
    )
    total_pages = (total + page_size - 1) // page_size

    return PaginatedResponse(
        data=[StockBalanceResponse.model_validate(b) for b in balances],
        meta=PaginationMeta(
            page=page,
            page_size=page_size,
            total=total,
            total_pages=total_pages,
        ),
    )


@router.get(
    "/products/{product_id}/stock",
    response_model=SuccessResponse[list[StockBalanceResponse]],
    summary="Get product stock across warehouses",
)
def get_product_stock(
    product_id: str,
    current_user: User = Depends(require_permission("inventory.read")),
    db: Session = Depends(get_db),
):
    """Get all stock balances for a specific product."""
    balances, _ = inventory_service.list_stock_balances(
        db,
        organization_id=current_user.organization_id,
        page=1,
        page_size=1000,
        product_id=product_id,
    )
    return SuccessResponse(
        data=[StockBalanceResponse.model_validate(b) for b in balances]
    )


# ==========================================
# Stock Movements
# ==========================================

@router.get(
    "/stock-movements",
    response_model=PaginatedResponse[StockMovementResponse],
    summary="List stock movements",
)
def list_stock_movements(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    product_id: Optional[str] = None,
    warehouse_id: Optional[str] = None,
    movement_type: Optional[str] = None,
    reference_type: Optional[str] = None,
    reference_id: Optional[str] = None,
    current_user: User = Depends(require_permission("inventory.movements.read")),
    db: Session = Depends(get_db),
):
    """List stock movements with filters."""
    movements, total = inventory_service.list_stock_movements(
        db,
        organization_id=current_user.organization_id,
        page=page,
        page_size=page_size,
        product_id=product_id,
        warehouse_id=warehouse_id,
        movement_type=movement_type,
        reference_type=reference_type,
        reference_id=reference_id,
    )
    total_pages = (total + page_size - 1) // page_size

    return PaginatedResponse(
        data=[StockMovementResponse.model_validate(m) for m in movements],
        meta=PaginationMeta(
            page=page,
            page_size=page_size,
            total=total,
            total_pages=total_pages,
        ),
    )


@router.get(
    "/stock-movements/{movement_id}",
    response_model=SuccessResponse[StockMovementResponse],
    summary="Get stock movement",
)
def get_stock_movement(
    movement_id: str,
    current_user: User = Depends(require_permission("inventory.movements.read")),
    db: Session = Depends(get_db),
):
    """Get stock movement by ID."""
    mvt = inventory_service.get_stock_movement(
        db, movement_id, current_user.organization_id
    )
    return SuccessResponse(data=StockMovementResponse.model_validate(mvt))


# ==========================================
# Stock Receipt
# ==========================================

@router.post(
    "/stock-receipts",
    response_model=SuccessResponse[list[StockMovementResponse]],
    status_code=status.HTTP_201_CREATED,
    summary="Create stock receipt",
)
def create_stock_receipt(
    payload: StockReceiptCreate,
    current_user: User = Depends(require_permission("inventory.receive")),
    db: Session = Depends(get_db),
):
    """Create a stock receipt (adds stock to warehouse)."""
    items = [item.model_dump() for item in payload.items]
    movements = inventory_service.create_stock_receipt(
        db,
        organization_id=current_user.organization_id,
        warehouse_id=payload.warehouse_id,
        items=items,
        reference_number=payload.reference_number,
        reason=payload.reason,
        created_by=current_user.id,
    )
    return SuccessResponse(
        data=[StockMovementResponse.model_validate(m) for m in movements]
    )


# ==========================================
# Stock Adjustment
# ==========================================

@router.post(
    "/stock-adjustments",
    response_model=SuccessResponse[list[StockMovementResponse]],
    status_code=status.HTTP_201_CREATED,
    summary="Create stock adjustment",
)
def create_stock_adjustment(
    payload: StockAdjustmentCreate,
    current_user: User = Depends(require_permission("inventory.adjust")),
    db: Session = Depends(get_db),
):
    """Create a stock adjustment (can be positive or negative)."""
    items = [item.model_dump() for item in payload.items]
    movements = inventory_service.create_stock_adjustment(
        db,
        organization_id=current_user.organization_id,
        warehouse_id=payload.warehouse_id,
        items=items,
        reason=payload.reason,
        created_by=current_user.id,
    )
    return SuccessResponse(
        data=[StockMovementResponse.model_validate(m) for m in movements]
    )


# ==========================================
# Stock Transfer
# ==========================================

@router.post(
    "/stock-transfers",
    response_model=SuccessResponse[list[StockMovementResponse]],
    status_code=status.HTTP_201_CREATED,
    summary="Create stock transfer",
)
def create_stock_transfer(
    payload: StockTransferCreate,
    current_user: User = Depends(require_permission("inventory.transfer")),
    db: Session = Depends(get_db),
):
    """Transfer stock between warehouses."""
    items = [item.model_dump() for item in payload.items]
    movements = inventory_service.create_stock_transfer(
        db,
        organization_id=current_user.organization_id,
        source_warehouse_id=payload.source_warehouse_id,
        destination_warehouse_id=payload.destination_warehouse_id,
        items=items,
        reason=payload.reason,
        created_by=current_user.id,
    )
    return SuccessResponse(
        data=[StockMovementResponse.model_validate(m) for m in movements]
    )


# ==========================================
# Inventory Summary
# ==========================================

@router.get(
    "/inventory/summary",
    response_model=SuccessResponse[InventorySummary],
    summary="Get inventory summary",
)
def get_inventory_summary(
    current_user: User = Depends(require_permission("inventory.read")),
    db: Session = Depends(get_db),
):
    """Get inventory summary for dashboard."""
    summary = inventory_service.get_inventory_summary(
        db, current_user.organization_id
    )
    return SuccessResponse(data=InventorySummary(**summary))
  
