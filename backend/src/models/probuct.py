"""
Nexora Product Models
Products, categories, units, formulas, and formula items.
"""

from decimal import Decimal
from typing import Optional

from sqlalchemy import Boolean, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import BaseModel


class ProductCategory(BaseModel):
    """Product category (can be hierarchical)."""

    __tablename__ = "product_categories"

    organization_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    parent_id: Mapped[Optional[str]] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("product_categories.id", ondelete="SET NULL"),
        nullable=True,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    code: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)

    # Relationships
    products: Mapped[list["Product"]] = relationship("Product", back_populates="category")


class Unit(BaseModel):
    """Unit of measurement."""

    __tablename__ = "units"

    organization_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    symbol: Mapped[str] = mapped_column(String(20), nullable=False)
    conversion_factor: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 6), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)


class Product(BaseModel):
    """Product (can be finished good, material, or both)."""

    __tablename__ = "products"

    organization_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    category_id: Mapped[Optional[str]] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("product_categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    unit_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("units.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    code: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    product_type: Mapped[str] = mapped_column(
        String(20), default="finished", nullable=False
    )  # finished | material | both

    min_stock_level: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 6), nullable=True)
    max_stock_level: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 6), nullable=True)
    reorder_level: Mapped[Optional[Decimal]] = mapped_column(Numeric(18, 6), nullable=True)

    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)

    # Relationships
    category: Mapped[Optional["ProductCategory"]] = relationship(
        "ProductCategory", back_populates="products"
    )
    unit: Mapped["Unit"] = relationship("Unit")
    formulas: Mapped[list["ProductFormula"]] = relationship(
        "ProductFormula", back_populates="product", cascade="all, delete-orphan"
    )


class ProductFormula(BaseModel):
    """Product formula / BOM."""

    __tablename__ = "product_formulas"

    organization_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    product_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    output_unit_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("units.id", ondelete="RESTRICT"),
        nullable=False,
    )

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    output_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="draft", nullable=False)
    # draft | active | inactive
    approved_by: Mapped[Optional[str]] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    product: Mapped["Product"] = relationship("Product", back_populates="formulas")
    items: Mapped[list["FormulaItem"]] = relationship(
        "FormulaItem", back_populates="formula", cascade="all, delete-orphan"
    )


class FormulaItem(BaseModel):
    """Material required for a product formula."""

    __tablename__ = "formula_items"

    formula_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("product_formulas.id", ondelete="CASCADE"),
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
    quantity_per_output: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)

    # Relationships
    formula: Mapped["ProductFormula"] = relationship("ProductFormula", back_populates="items")
    material_product: Mapped["Product"] = relationship("Product")
    unit: Mapped["Unit"] = relationship("Unit")
  
