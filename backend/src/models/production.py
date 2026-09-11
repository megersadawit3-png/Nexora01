"""
Nexora Production Models
Production orders and material consumption records.
"""

from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import BaseModel


class ProductionOrder(BaseModel):
    """Production order for manufacturing a product."""

    __tablename__ = "production_orders"

    organization_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    product_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    formula_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("product_formulas.id", ondelete="RESTRICT"),
        nullable=False,
    )
    warehouse_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("warehouses.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    output_unit_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("units.id", ondelete="RESTRICT"),
        nullable=False,
    )

    order_number: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    grn_number: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)

    quantity_planned: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    quantity_produced: Mapped[Decimal] = mapped_column(
        Numeric(18, 6), default=0, nullable=False
    )
    quantity_waste: Mapped[Decimal] = mapped_column(
        Numeric(18, 6), default=0, nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30), default="draft", nullable=False, index=True
    )
    # draft | approved | in_production | completed | cancelled

    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_by: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    approved_by: Mapped[Optional[str]] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    completed_by: Mapped[Optional[str]] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    approved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    materials: Mapped[list["ProductionMaterial"]] = relationship(
        "ProductionMaterial", back_populates="production_order", cascade="all, delete-orphan"
    )


class ProductionMaterial(BaseModel):
    """Material consumed in a production order."""

    __tablename__ = "production_materials"

    production_order_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("production_orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    material_product_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    unit_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("units.id", ondelete="RESTRICT"),
        nullable=False,
    )

    planned_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    consumed_quantity: Mapped[Decimal] = mapped_column(
        Numeric(18, 6), default=0, nullable=False
    )

    # Relationships
    production_order: Mapped["ProductionOrder"] = relationship(
        "ProductionOrder", back_populates="materials"
    )
  
