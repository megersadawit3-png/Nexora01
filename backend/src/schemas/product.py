"""
Nexora Product Schemas
"""

from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field


# ==========================================
# Product Category
# ==========================================

class ProductCategoryBase(BaseModel):
    """Base product category fields."""

    name: str = Field(..., min_length=1, max_length=200)
    code: str = Field(..., min_length=1, max_length=50)
    description: Optional[str] = None
    parent_id: Optional[str] = None


class ProductCategoryCreate(ProductCategoryBase):
    """Schema for creating a category."""


class ProductCategoryUpdate(BaseModel):
    """Schema for updating a category."""

    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    parent_id: Optional[str] = None
    status: Optional[str] = None


class ProductCategoryResponse(BaseModel):
    """Product category response schema."""

    id: str
    organization_id: str
    parent_id: Optional[str] = None
    name: str
    code: str
    description: Optional[str] = None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ==========================================
# Unit
# ==========================================

class UnitBase(BaseModel):
    """Base unit fields."""

    name: str = Field(..., min_length=1, max_length=100)
    symbol: str = Field(..., min_length=1, max_length=20)
    conversion_factor: Optional[Decimal] = None


class UnitCreate(UnitBase):
    """Schema for creating a unit."""


class UnitUpdate(BaseModel):
    """Schema for updating a unit."""

    name: Optional[str] = Field(None, min_length=1, max_length=100)
    symbol: Optional[str] = Field(None, min_length=1, max_length=20)
    conversion_factor: Optional[Decimal] = None
    status: Optional[str] = None


class UnitResponse(BaseModel):
    """Unit response schema."""

    id: str
    organization_id: str
    name: str
    symbol: str
    conversion_factor: Optional[Decimal] = None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ==========================================
# Product
# ==========================================

class ProductBase(BaseModel):
    """Base product fields."""

    code: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    product_type: str = Field("finished", pattern="^(finished|material|both)$")
    category_id: Optional[str] = None
    unit_id: str
    min_stock_level: Optional[Decimal] = None
    max_stock_level: Optional[Decimal] = None
    reorder_level: Optional[Decimal] = None


class ProductCreate(ProductBase):
    """Schema for creating a product."""


class ProductUpdate(BaseModel):
    """Schema for updating a product."""

    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    product_type: Optional[str] = Field(None, pattern="^(finished|material|both)$")
    category_id: Optional[str] = None
    unit_id: Optional[str] = None
    min_stock_level: Optional[Decimal] = None
    max_stock_level: Optional[Decimal] = None
    reorder_level: Optional[Decimal] = None
    status: Optional[str] = None


class ProductResponse(BaseModel):
    """Product response schema."""

    id: str
    organization_id: str
    category_id: Optional[str] = None
    unit_id: str
    code: str
    name: str
    description: Optional[str] = None
    product_type: str
    min_stock_level: Optional[Decimal] = None
    max_stock_level: Optional[Decimal] = None
    reorder_level: Optional[Decimal] = None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ==========================================
# Formula
# ==========================================

class FormulaItemCreate(BaseModel):
    """Schema for a formula item."""

    material_product_id: str
    unit_id: str
    quantity_per_output: Decimal = Field(..., gt=0)


class FormulaItemResponse(BaseModel):
    """Formula item response schema."""

    id: str
    material_product_id: str
    unit_id: str
    quantity_per_output: Decimal

    model_config = {"from_attributes": True}


class ProductFormulaCreate(BaseModel):
    """Schema for creating a formula."""

    name: str = Field(..., min_length=1, max_length=200)
    output_quantity: Decimal = Field(..., gt=0)
    output_unit_id: str
    notes: Optional[str] = None
    items: list[FormulaItemCreate] = Field(..., min_items=1)


class ProductFormulaUpdate(BaseModel):
    """Schema for updating a formula."""

    name: Optional[str] = Field(None, min_length=1, max_length=200)
    notes: Optional[str] = None
    status: Optional[str] = None


class ProductFormulaResponse(BaseModel):
    """Product formula response schema."""

    id: str
    organization_id: str
    product_id: str
    name: str
    version: int
    output_quantity: Decimal
    output_unit_id: str
    status: str
    approved_by: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProductFormulaWithItems(ProductFormulaResponse):
    """Formula with its items."""

    items: list[FormulaItemResponse] = Field(default_factory=list)
  
