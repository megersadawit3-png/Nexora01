"""
Nexora Sales Schemas
Customers, Sales Orders, Sales Order Items.
"""

from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


# ==========================================
# Customer
# ==========================================

class CustomerBase(BaseModel):
    """Base customer fields."""

    code: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=1, max_length=200)
    contact_person: Optional[str] = Field(None, max_length=200)
    phone: Optional[str] = Field(None, max_length=50)
    email: Optional[EmailStr] = None
    address: Optional[str] = None
    tax_id: Optional[str] = Field(None, max_length=50)
    credit_limit: Decimal = Field(Decimal("0"), ge=0)
    payment_terms: Optional[str] = Field(None, max_length=100)


class CustomerCreate(CustomerBase):
    """Schema for creating a customer."""


class CustomerUpdate(BaseModel):
    """Schema for updating a customer."""

    name: Optional[str] = Field(None, min_length=1, max_length=200)
    contact_person: Optional[str] = Field(None, max_length=200)
    phone: Optional[str] = Field(None, max_length=50)
    email: Optional[EmailStr] = None
    address: Optional[str] = None
    tax_id: Optional[str] = Field(None, max_length=50)
    credit_limit: Optional[Decimal] = Field(None, ge=0)
    payment_terms: Optional[str] = Field(None, max_length=100)
    status: Optional[str] = None


class CustomerResponse(BaseModel):
    """Customer response schema."""

    id: str
    organization_id: str
    code: str
    name: str
    contact_person: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    tax_id: Optional[str] = None
    credit_limit: Decimal
    payment_terms: Optional[str] = None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ==========================================
# Sales Order Items
# ==========================================

class SalesOrderItemCreate(BaseModel):
    """Schema for creating a sales order item."""

    product_id: str
    unit_id: str
    quantity: Decimal = Field(..., gt=0)
    unit_price: Decimal = Field(..., ge=0)


class SalesOrderItemResponse(BaseModel):
    """Sales order item response schema."""

    id: str
    product_id: str
    unit_id: str
    quantity: Decimal
    unit_price: Decimal
    line_total: Decimal

    model_config = {"from_attributes": True}


# ==========================================
# Sales Order
# ==========================================

class SalesOrderCreate(BaseModel):
    """Schema for creating a sales order."""

    customer_id: Optional[str] = None
    warehouse_id: str
    items: list[SalesOrderItemCreate] = Field(..., min_items=1)
    discount: Decimal = Field(Decimal("0"), ge=0)
    tax: Decimal = Field(Decimal("0"), ge=0)
    notes: Optional[str] = None


class SalesOrderUpdate(BaseModel):
    """Schema for updating a sales order (draft only)."""

    customer_id: Optional[str] = None
    warehouse_id: Optional[str] = None
    discount: Optional[Decimal] = Field(None, ge=0)
    tax: Optional[Decimal] = Field(None, ge=0)
    notes: Optional[str] = None


class SalesOrderResponse(BaseModel):
    """Sales order response schema."""

    id: str
    organization_id: str
    customer_id: Optional[str] = None
    warehouse_id: str
    order_number: str
    status: str
    subtotal: Decimal
    discount: Decimal
    tax: Decimal
    total_amount: Decimal
    notes: Optional[str] = None
    created_by: str
    confirmed_by: Optional[str] = None
    completed_by: Optional[str] = None
    confirmed_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SalesOrderWithItems(SalesOrderResponse):
    """Sales order with items list."""

    items: list[SalesOrderItemResponse] = Field(default_factory=list)
