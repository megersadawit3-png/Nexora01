"""
Nexora Inventory Schemas
Warehouses, Stock Balances, Stock Movements.
"""

from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field


# ==========================================
# Warehouse
# ==========================================

class WarehouseBase(BaseModel):
    """Base warehouse fields."""

    name: str = Field(..., min_length=1, max_length=200)
    code: str = Field(..., min_length=1, max_length=50)
    address: Optional[str] = None
    branch_id: Optional[str] = None


class WarehouseCreate(WarehouseBase):
    """Schema for creating a warehouse."""


class WarehouseUpdate(BaseModel):
    """Schema for updating a warehouse."""

    name: Optional[str] = Field(None, min_length=1, max_length=200)
    address: Optional[str] = None
    branch_id: Optional[str] = None
    status: Optional[str] = None


class WarehouseResponse(BaseModel):
    """Warehouse response schema."""

    id: str
    organization_id: str
    branch_id: Optional[str] = None
    name: str
    code: str
    address: Optional[str] = None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ==========================================
# Stock Balance
# ==========================================

class StockBalanceResponse(BaseModel):
    """Stock balance response schema."""

    id: str
    organization_id: str
    warehouse_id: str
    product_id: str
    quantity: Decimal
    reserved_quantity: Decimal
    updated_at: datetime

    model_config = {"from_attributes": True}


class StockBalanceWithProduct(StockBalanceResponse):
    """Stock balance with product details."""

    product_code: Optional[str] = None
    product_name: Optional[str] = None
    unit_symbol: Optional[str] = None


# ==========================================
# Stock Movement
# ==========================================

class StockMovementResponse(BaseModel):
    """Stock movement response schema."""

    id: str
    organization_id: str
    warehouse_id: str
    product_id: str
    unit_id: str
    movement_type: str
    quantity: Decimal
    balance_after: Decimal
    reference_type: Optional[str] = None
    reference_id: Optional[str] = None
    reference_number: Optional[str] = None
    reason: Optional[str] = None
    created_by: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ==========================================
# Stock Receipt
# ==========================================

class StockReceiptItem(BaseModel):
    """Stock receipt item."""

    product_id: str
    quantity: Decimal = Field(..., gt=0)
    unit_id: str


class StockReceiptCreate(BaseModel):
    """Schema for creating a stock receipt."""

    warehouse_id: str
    reference_number: Optional[str] = None
    reason: Optional[str] = None
    items: list[StockReceiptItem] = Field(..., min_items=1)


# ==========================================
# Stock Adjustment
# ==========================================

class StockAdjustmentItem(BaseModel):
    """Stock adjustment item."""

    product_id: str
    quantity: Decimal  # can be positive or negative
    unit_id: str


class StockAdjustmentCreate(BaseModel):
    """Schema for creating a stock adjustment."""

    warehouse_id: str
    reason: str = Field(..., min_length=1)
    items: list[StockAdjustmentItem] = Field(..., min_items=1)


# ==========================================
# Stock Transfer
# ==========================================

class StockTransferItem(BaseModel):
    """Stock transfer item."""

    product_id: str
    quantity: Decimal = Field(..., gt=0)
    unit_id: str


class StockTransferCreate(BaseModel):
    """Schema for creating a stock transfer."""

    source_warehouse_id: str
    destination_warehouse_id: str
    reason: Optional[str] = None
    items: list[StockTransferItem] = Field(..., min_items=1)


class StockTransferResponse(BaseModel):
    """Stock transfer response schema."""

    id: str
    organization_id: str
    source_warehouse_id: str
    destination_warehouse_id: str
    reference_number: Optional[str] = None
    status: str
    reason: Optional[str] = None
    created_by: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ==========================================
# Inventory Summary
# ==========================================

class InventorySummary(BaseModel):
    """Inventory summary dashboard data."""

    total_products: int = 0
    total_stock_quantity: Decimal = Decimal("0")
    low_stock_count: int = 0
    out_of_stock_count: int = 0
    warehouse_count: int = 0
    recent_movements_count: int = 0
  
