"""
Nexora Product Service
Business logic for products, categories, units, and formulas.
"""

from decimal import Decimal
from typing import Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session

from src.core.exceptions import (
    DuplicateError,
    NotFoundError,
    ValidationError,
)
from src.models.product import (
    FormulaItem,
    Product,
    ProductCategory,
    ProductFormula,
    Unit,
)


class ProductService:
    """Product management business logic."""

    # ==========================================
    # Product Categories
    # ==========================================

    @staticmethod
    def list_categories(
        db: Session,
        organization_id: str,
        search: Optional[str] = None,
        status: Optional[str] = None,
    ) -> list[ProductCategory]:
        """List product categories."""
        query = db.query(ProductCategory).filter(
            ProductCategory.organization_id == organization_id
        )
        if search:
            query = query.filter(ProductCategory.name.ilike(f"%{search}%"))
        if status:
            query = query.filter(ProductCategory.status == status)
        return query.order_by(ProductCategory.name.asc()).all()

    @staticmethod
    def get_category(
        db: Session, category_id: str, organization_id: str
    ) -> ProductCategory:
        """Get category by ID."""
        cat = (
            db.query(ProductCategory)
            .filter(
                ProductCategory.id == category_id,
                ProductCategory.organization_id == organization_id,
            )
            .first()
        )
        if not cat:
            raise NotFoundError("ProductCategory")
        return cat

    @staticmethod
    def create_category(
        db: Session,
        organization_id: str,
        name: str,
        code: str,
        description: Optional[str] = None,
        parent_id: Optional[str] = None,
    ) -> ProductCategory:
        """Create a product category."""
        existing = (
            db.query(ProductCategory)
            .filter(
                ProductCategory.organization_id == organization_id,
                ProductCategory.code == code,
            )
            .first()
        )
        if existing:
            raise DuplicateError("category code")

        if parent_id:
            parent = ProductService.get_category(db, parent_id, organization_id)
            if parent.status != "active":
                raise ValidationError("Parent category is not active")

        cat = ProductCategory(
            organization_id=organization_id,
            parent_id=parent_id,
            name=name,
            code=code,
            description=description,
            status="active",
        )
        db.add(cat)
        db.commit()
        db.refresh(cat)
        return cat

    @staticmethod
    def update_category(
        db: Session, cat: ProductCategory, **updates
    ) -> ProductCategory:
        """Update category fields."""
        allowed = {"name", "description", "parent_id", "status"}
        for field, value in updates.items():
            if field in allowed and value is not None:
                setattr(cat, field, value)
        db.commit()
        db.refresh(cat)
        return cat

    @staticmethod
    def deactivate_category(db: Session, cat: ProductCategory) -> ProductCategory:
        """Deactivate a category."""
        cat.status = "inactive"
        db.commit()
        db.refresh(cat)
        return cat

    # ==========================================
    # Units
    # ==========================================

    @staticmethod
    def list_units(
        db: Session,
        organization_id: str,
        search: Optional[str] = None,
        status: Optional[str] = None,
    ) -> list[Unit]:
        """List units."""
        query = db.query(Unit).filter(Unit.organization_id == organization_id)
        if search:
            query = query.filter(Unit.name.ilike(f"%{search}%"))
        if status:
            query = query.filter(Unit.status == status)
        return query.order_by(Unit.name.asc()).all()

    @staticmethod
    def get_unit(db: Session, unit_id: str, organization_id: str) -> Unit:
        """Get unit by ID."""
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
        return unit

    @staticmethod
    def create_unit(
        db: Session,
        organization_id: str,
        name: str,
        symbol: str,
        conversion_factor: Optional[Decimal] = None,
    ) -> Unit:
        """Create a unit."""
        if conversion_factor is not None and conversion_factor <= 0:
            raise ValidationError("Conversion factor must be greater than 0")

        unit = Unit(
            organization_id=organization_id,
            name=name,
            symbol=symbol,
            conversion_factor=conversion_factor,
            status="active",
        )
        db.add(unit)
        db.commit()
        db.refresh(unit)
        return unit

    @staticmethod
    def update_unit(db: Session, unit: Unit, **updates) -> Unit:
        """Update unit fields."""
        if "conversion_factor" in updates:
            cf = updates["conversion_factor"]
            if cf is not None and cf <= 0:
                raise ValidationError("Conversion factor must be greater than 0")

        allowed = {"name", "symbol", "conversion_factor", "status"}
        for field, value in updates.items():
            if field in allowed and value is not None:
                setattr(unit, field, value)
        db.commit()
        db.refresh(unit)
        return unit

    @staticmethod
    def deactivate_unit(db: Session, unit: Unit) -> Unit:
        """Deactivate a unit."""
        unit.status = "inactive"
        db.commit()
        db.refresh(unit)
        return unit

    # ==========================================
    # Products
    # ==========================================

    @staticmethod
    def list_products(
        db: Session,
        organization_id: str,
        page: int = 1,
        page_size: int = 25,
        search: Optional[str] = None,
        status: Optional[str] = None,
        category_id: Optional[str] = None,
        product_type: Optional[str] = None,
    ) -> tuple[list[Product], int]:
        """List products with filters and pagination."""
        query = db.query(Product).filter(
            Product.organization_id == organization_id
        )

        if search:
            search_pattern = f"%{search}%"
            query = query.filter(
                or_(
                    Product.code.ilike(search_pattern),
                    Product.name.ilike(search_pattern),
                )
            )

        if status:
            query = query.filter(Product.status == status)
        if category_id:
            query = query.filter(Product.category_id == category_id)
        if product_type:
            query = query.filter(
                or_(
                    Product.product_type == product_type,
                    Product.product_type == "both",
                )
            )

        total = query.count()
        offset = (page - 1) * page_size
        products = (
            query.order_by(Product.name.asc())
            .offset(offset)
            .limit(page_size)
            .all()
        )
        return products, total

    @staticmethod
    def get_product(
        db: Session, product_id: str, organization_id: str
    ) -> Product:
        """Get product by ID."""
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
        return product

    @staticmethod
    def create_product(
        db: Session,
        organization_id: str,
        code: str,
        name: str,
        unit_id: str,
        product_type: str = "finished",
        description: Optional[str] = None,
        category_id: Optional[str] = None,
        min_stock_level: Optional[Decimal] = None,
        max_stock_level: Optional[Decimal] = None,
        reorder_level: Optional[Decimal] = None,
    ) -> Product:
        """Create a product."""
        # Check duplicate code in organization
        existing = (
            db.query(Product)
            .filter(
                Product.organization_id == organization_id,
                Product.code == code,
            )
            .first()
        )
        if existing:
            raise DuplicateError("product code")

        # Validate unit
        ProductService.get_unit(db, unit_id, organization_id)

        # Validate category
        if category_id:
            ProductService.get_category(db, category_id, organization_id)

        # Validate product type
        if product_type not in ("finished", "material", "both"):
            raise ValidationError(
                "product_type must be 'finished', 'material', or 'both'"
            )

        product = Product(
            organization_id=organization_id,
            category_id=category_id,
            unit_id=unit_id,
            code=code,
            name=name,
            description=description,
            product_type=product_type,
            min_stock_level=min_stock_level,
            max_stock_level=max_stock_level,
            reorder_level=reorder_level,
            status="active",
        )
        db.add(product)
        db.commit()
        db.refresh(product)
        return product

    @staticmethod
    def update_product(
        db: Session, product: Product, organization_id: str, **updates
    ) -> Product:
        """Update product fields."""
        # Validate unit if changing
        if "unit_id" in updates and updates["unit_id"]:
            ProductService.get_unit(db, updates["unit_id"], organization_id)

        # Validate category if changing
        if "category_id" in updates and updates["category_id"]:
            ProductService.get_category(db, updates["category_id"], organization_id)

        # Validate product type
        if "product_type" in updates and updates["product_type"]:
            if updates["product_type"] not in ("finished", "material", "both"):
                raise ValidationError(
                    "product_type must be 'finished', 'material', or 'both'"
                )

        allowed = {
            "name",
            "description",
            "product_type",
            "category_id",
            "unit_id",
            "min_stock_level",
            "max_stock_level",
            "reorder_level",
            "status",
        }
        for field, value in updates.items():
            if field in allowed and value is not None:
                setattr(product, field, value)
        db.commit()
        db.refresh(product)
        return product

    @staticmethod
    def deactivate_product(db: Session, product: Product) -> Product:
        """Deactivate a product (soft delete)."""
        product.status = "inactive"
        db.commit()
        db.refresh(product)
        return product

    # ==========================================
    # Formulas
    # ==========================================

    @staticmethod
    def list_formulas(
        db: Session, product_id: str, organization_id: str
    ) -> list[ProductFormula]:
        """List formulas for a product."""
        ProductService.get_product(db, product_id, organization_id)
        return (
            db.query(ProductFormula)
            .filter(
                ProductFormula.product_id == product_id,
                ProductFormula.organization_id == organization_id,
            )
            .order_by(ProductFormula.version.desc())
            .all()
        )

    @staticmethod
    def get_formula(
        db: Session, formula_id: str, organization_id: str
    ) -> ProductFormula:
        """Get formula by ID."""
        formula = (
            db.query(ProductFormula)
            .filter(
                ProductFormula.id == formula_id,
                ProductFormula.organization_id == organization_id,
            )
            .first()
        )
        if not formula:
            raise NotFoundError("ProductFormula")
        return formula

    @staticmethod
    def create_formula(
        db: Session,
        organization_id: str,
        product_id: str,
        name: str,
        output_quantity: Decimal,
        output_unit_id: str,
        items: list[dict],
        notes: Optional[str] = None,
    ) -> ProductFormula:
        """Create a new formula version for a product."""
        product = ProductService.get_product(db, product_id, organization_id)

        if product.product_type not in ("finished", "both"):
            raise ValidationError(
                "Only finished products or 'both' type can have formulas"
            )

        if output_quantity <= 0:
            raise ValidationError("Output quantity must be greater than 0")

        if not items:
            raise ValidationError("Formula must have at least one material item")

        # Validate output unit
        ProductService.get_unit(db, output_unit_id, organization_id)

        # Get next version number
        latest = (
            db.query(ProductFormula)
            .filter(ProductFormula.product_id == product_id)
            .order_by(ProductFormula.version.desc())
            .first()
        )
        next_version = (latest.version + 1) if latest else 1

        formula = ProductFormula(
            organization_id=organization_id,
            product_id=product_id,
            name=name,
            version=next_version,
            output_quantity=output_quantity,
            output_unit_id=output_unit_id,
            status="draft",
            notes=notes,
        )
        db.add(formula)
        db.flush()

        # Add items
        for item in items:
            material_id = item.get("material_product_id")
            unit_id = item.get("unit_id")
            qty = item.get("quantity_per_output")

            if not material_id or not unit_id or qty is None:
                raise ValidationError(
                    "Formula item must have material_product_id, unit_id, and quantity_per_output"
                )

            if qty <= 0:
                raise ValidationError("Formula item quantity must be greater than 0")

            # Validate material
            material = ProductService.get_product(
                db, material_id, organization_id
            )
            if material.product_type not in ("material", "both"):
                raise ValidationError(
                    f"Product '{material.name}' cannot be used as a material"
                )

            if material_id == product_id:
                raise ValidationError(
                    "Product cannot reference itself as a material"
                )

            ProductService.get_unit(db, unit_id, organization_id)

            db.add(
                FormulaItem(
                    formula_id=formula.id,
                    material_product_id=material_id,
                    unit_id=unit_id,
                    quantity_per_output=qty,
                )
            )

        db.commit()
        db.refresh(formula)
        return formula

    @staticmethod
    def get_formula_items(
        db: Session, formula_id: str
    ) -> list[FormulaItem]:
        """Get all items for a formula."""
        return (
            db.query(FormulaItem)
            .filter(FormulaItem.formula_id == formula_id)
            .all()
        )

    @staticmethod
    def approve_formula(
        db: Session,
        formula: ProductFormula,
        approved_by: str,
    ) -> ProductFormula:
        """Approve a formula (draft -> active)."""
        if formula.status != "draft":
            raise ValidationError(
                f"Cannot approve formula with status '{formula.status}'"
            )

        # Deactivate other active formulas for this product
        db.query(ProductFormula).filter(
            ProductFormula.product_id == formula.product_id,
            ProductFormula.status == "active",
            ProductFormula.id != formula.id,
        ).update({"status": "inactive"})

        formula.status = "active"
        formula.approved_by = approved_by
        db.commit()
        db.refresh(formula)
        return formula

    @staticmethod
    def deactivate_formula(
        db: Session, formula: ProductFormula
    ) -> ProductFormula:
        """Deactivate a formula."""
        if formula.status == "active":
            raise ValidationError("Cannot deactivate an active formula directly")

        formula.status = "inactive"
        db.commit()
        db.refresh(formula)
        return formula


product_service = ProductService()
