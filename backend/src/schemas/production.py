"""
Nexora Production Schemas
"""

from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field


# ==========================================
# Production Material
# ==========================================

class ProductionMaterialResponse(BaseModel):
    """Production material response schema."""

    id: str
    material_product_id: str
    unit_id: str
    planned_quantity: Decimal
    consumed_quantity: Decimal

    model_config = {"from_attributes": True}


class ConsumeMaterialItem(BaseModel):
    """Schema for consuming a material."""

    material_product_id: str
    quantity: Decimal = Field(..., gt=0)
    unit_id: str


class ConsumeMaterialsRequest(BaseModel):
    """Schema for consuming materials."""

    items: list[ConsumeMaterialItem] = Field(..., min_items=1)


# ==========================================
# Production Order
# ==========================================

class ProductionOrderCreate(BaseModel):
    """Schema for creating a production order."""

    product_id: str
    formula_id: str
    planned_quantity: Decimal = Field(..., gt=0)
    warehouse_id: str
    output_unit_id: str
    grn_number: Optional[str] = None
    notes: Optional[str] = None


class ProductionOrderUpdate(BaseModel):
    """Schema for updating a production order (draft only)."""

    planned_quantity: Optional[Decimal] = Field(None, gt=0)
    warehouse_id: Optional[str] = None
    grn_number: Optional[str] = None
    notes: Optional[str] = None


class ProductionOrderComplete(BaseModel):
    """Schema for completing a production order."""

    actual_quantity: Decimal = Field(..., gt=0)
    waste_quantity: Decimal = Field(Decimal("0"), ge=0)
    grn_number: Optional[str] = None
    notes: Optional[str] = None


class ProductionOrderResponse(BaseModel):
    """Production order response schema."""

    id: str
    organization_id: str
    product_id: str
    formula_id: str
    warehouse_id: str
    output_unit_id: str
    order_number: str
    grn_number: Optional[str] = None
    quantity_planned: Decimal
    quantity_produced: Decimal
    quantity_waste: Decimal
    status: str
    notes: Optional[str] = None
    created_by: str
    approved_by: Optional[str] = None
    completed_by: Optional[str] = None
    approved_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProductionOrderWithMaterials(ProductionOrderResponse):
    """Production order with materials list."""

    materials: list[ProductionMaterialResponse] = Field(default_factory=list)


# ==========================================
# Material Requirements
# ==========================================

class MaterialRequirement(BaseModel):
    """Material requirement calculation result."""

    material_product_id: str
    material_name: str
    unit_id: str
    unit_symbol: str
    required_quantity: Decimal
    available_quantity: Decimal
    shortage_quantity: Decimal
  
