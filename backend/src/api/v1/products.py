"""
Nexora Product, Category, Unit & Formula API Endpoints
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
from src.schemas.product import (
    FormulaItemResponse,
    ProductCategoryCreate,
    ProductCategoryResponse,
    ProductCategoryUpdate,
    ProductCreate,
    ProductFormulaCreate,
    ProductFormulaResponse,
    ProductFormulaWithItems,
    ProductResponse,
    ProductUpdate,
    UnitCreate,
    UnitResponse,
    UnitUpdate,
)
from src.services.product_service import product_service

router = APIRouter(tags=["Products"])


# ==========================================
# Product Categories
# ==========================================

@router.get(
    "/product-categories",
    response_model=SuccessResponse[list[ProductCategoryResponse]],
    summary="List product categories",
)
def list_categories(
    search: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: User = Depends(require_permission("product_categories.read")),
    db: Session = Depends(get_db),
):
    """List all product categories."""
    cats = product_service.list_categories(
        db,
        organization_id=current_user.organization_id,
        search=search,
        status=status_filter,
    )
    return SuccessResponse(
        data=[ProductCategoryResponse.model_validate(c) for c in cats]
    )


@router.post(
    "/product-categories",
    response_model=SuccessResponse[ProductCategoryResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create product category",
)
def create_category(
    payload: ProductCategoryCreate,
    current_user: User = Depends(require_permission("product_categories.manage")),
    db: Session = Depends(get_db),
):
    """Create a new product category."""
    cat = product_service.create_category(
        db,
        organization_id=current_user.organization_id,
        name=payload.name,
        code=payload.code,
        description=payload.description,
        parent_id=payload.parent_id,
    )
    return SuccessResponse(data=ProductCategoryResponse.model_validate(cat))


@router.get(
    "/product-categories/{category_id}",
    response_model=SuccessResponse[ProductCategoryResponse],
    summary="Get product category",
)
def get_category(
    category_id: str,
    current_user: User = Depends(require_permission("product_categories.read")),
    db: Session = Depends(get_db),
):
    """Get product category by ID."""
    cat = product_service.get_category(
        db, category_id, current_user.organization_id
    )
    return SuccessResponse(data=ProductCategoryResponse.model_validate(cat))


@router.patch(
    "/product-categories/{category_id}",
    response_model=SuccessResponse[ProductCategoryResponse],
    summary="Update product category",
)
def update_category(
    category_id: str,
    payload: ProductCategoryUpdate,
    current_user: User = Depends(require_permission("product_categories.manage")),
    db: Session = Depends(get_db),
):
    """Update product category."""
    cat = product_service.get_category(
        db, category_id, current_user.organization_id
    )
    updates = payload.model_dump(exclude_unset=True)
    cat = product_service.update_category(db, cat, **updates)
    return SuccessResponse(data=ProductCategoryResponse.model_validate(cat))


@router.delete(
    "/product-categories/{category_id}",
    response_model=MessageResponse,
    summary="Deactivate product category",
)
def deactivate_category(
    category_id: str,
    current_user: User = Depends(require_permission("product_categories.manage")),
    db: Session = Depends(get_db),
):
    """Deactivate product category."""
    cat = product_service.get_category(
        db, category_id, current_user.organization_id
    )
    product_service.deactivate_category(db, cat)
    return MessageResponse(message="Category deactivated successfully")


# ==========================================
# Units
# ==========================================

@router.get(
    "/units",
    response_model=SuccessResponse[list[UnitResponse]],
    summary="List units",
)
def list_units(
    search: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: User = Depends(require_permission("units.read")),
    db: Session = Depends(get_db),
):
    """List all units."""
    units = product_service.list_units(
        db,
        organization_id=current_user.organization_id,
        search=search,
        status=status_filter,
    )
    return SuccessResponse(data=[UnitResponse.model_validate(u) for u in units])


@router.post(
    "/units",
    response_model=SuccessResponse[UnitResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create unit",
)
def create_unit(
    payload: UnitCreate,
    current_user: User = Depends(require_permission("units.manage")),
    db: Session = Depends(get_db),
):
    """Create a new unit."""
    unit = product_service.create_unit(
        db,
        organization_id=current_user.organization_id,
        name=payload.name,
        symbol=payload.symbol,
        conversion_factor=payload.conversion_factor,
    )
    return SuccessResponse(data=UnitResponse.model_validate(unit))


@router.get(
    "/units/{unit_id}",
    response_model=SuccessResponse[UnitResponse],
    summary="Get unit",
)
def get_unit(
    unit_id: str,
    current_user: User = Depends(require_permission("units.read")),
    db: Session = Depends(get_db),
):
    """Get unit by ID."""
    unit = product_service.get_unit(db, unit_id, current_user.organization_id)
    return SuccessResponse(data=UnitResponse.model_validate(unit))


@router.patch(
    "/units/{unit_id}",
    response_model=SuccessResponse[UnitResponse],
    summary="Update unit",
)
def update_unit(
    unit_id: str,
    payload: UnitUpdate,
    current_user: User = Depends(require_permission("units.manage")),
    db: Session = Depends(get_db),
):
    """Update unit."""
    unit = product_service.get_unit(db, unit_id, current_user.organization_id)
    updates = payload.model_dump(exclude_unset=True)
    unit = product_service.update_unit(db, unit, **updates)
    return SuccessResponse(data=UnitResponse.model_validate(unit))


@router.delete(
    "/units/{unit_id}",
    response_model=MessageResponse,
    summary="Deactivate unit",
)
def deactivate_unit(
    unit_id: str,
    current_user: User = Depends(require_permission("units.manage")),
    db: Session = Depends(get_db),
):
    """Deactivate unit."""
    unit = product_service.get_unit(db, unit_id, current_user.organization_id)
    product_service.deactivate_unit(db, unit)
    return MessageResponse(message="Unit deactivated successfully")


# ==========================================
# Products
# ==========================================

@router.get(
    "/products",
    response_model=PaginatedResponse[ProductResponse],
    summary="List products",
)
def list_products(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    search: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    category_id: Optional[str] = None,
    product_type: Optional[str] = None,
    current_user: User = Depends(require_permission("products.read")),
    db: Session = Depends(get_db),
):
    """List products with filters and pagination."""
    products, total = product_service.list_products(
        db,
        organization_id=current_user.organization_id,
        page=page,
        page_size=page_size,
        search=search,
        status=status_filter,
        category_id=category_id,
        product_type=product_type,
    )
    total_pages = (total + page_size - 1) // page_size

    return PaginatedResponse(
        data=[ProductResponse.model_validate(p) for p in products],
        meta=PaginationMeta(
            page=page,
            page_size=page_size,
            total=total,
            total_pages=total_pages,
        ),
    )


@router.post(
    "/products",
    response_model=SuccessResponse[ProductResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create product",
)
def create_product(
    payload: ProductCreate,
    current_user: User = Depends(require_permission("products.create")),
    db: Session = Depends(get_db),
):
    """Create a new product."""
    product = product_service.create_product(
        db,
        organization_id=current_user.organization_id,
        code=payload.code,
        name=payload.name,
        unit_id=payload.unit_id,
        product_type=payload.product_type,
        description=payload.description,
        category_id=payload.category_id,
        min_stock_level=payload.min_stock_level,
        max_stock_level=payload.max_stock_level,
        reorder_level=payload.reorder_level,
    )
    return SuccessResponse(data=ProductResponse.model_validate(product))


@router.get(
    "/products/{product_id}",
    response_model=SuccessResponse[ProductResponse],
    summary="Get product",
)
def get_product(
    product_id: str,
    current_user: User = Depends(require_permission("products.read")),
    db: Session = Depends(get_db),
):
    """Get product by ID."""
    product = product_service.get_product(
        db, product_id, current_user.organization_id
    )
    return SuccessResponse(data=ProductResponse.model_validate(product))


@router.patch(
    "/products/{product_id}",
    response_model=SuccessResponse[ProductResponse],
    summary="Update product",
)
def update_product(
    product_id: str,
    payload: ProductUpdate,
    current_user: User = Depends(require_permission("products.update")),
    db: Session = Depends(get_db),
):
    """Update product."""
    product = product_service.get_product(
        db, product_id, current_user.organization_id
    )
    updates = payload.model_dump(exclude_unset=True)
    product = product_service.update_product(
        db, product, current_user.organization_id, **updates
    )
    return SuccessResponse(data=ProductResponse.model_validate(product))


@router.delete(
    "/products/{product_id}",
    response_model=MessageResponse,
    summary="Deactivate product",
)
def deactivate_product(
    product_id: str,
    current_user: User = Depends(require_permission("products.delete")),
    db: Session = Depends(get_db),
):
    """Deactivate a product."""
    product = product_service.get_product(
        db, product_id, current_user.organization_id
    )
    product_service.deactivate_product(db, product)
    return MessageResponse(message="Product deactivated successfully")


# ==========================================
# Product Formulas
# ==========================================

@router.get(
    "/products/{product_id}/formulas",
    response_model=SuccessResponse[list[ProductFormulaResponse]],
    summary="List product formulas",
)
def list_formulas(
    product_id: str,
    current_user: User = Depends(require_permission("formulas.read")),
    db: Session = Depends(get_db),
):
    """List all formula versions for a product."""
    formulas = product_service.list_formulas(
        db, product_id, current_user.organization_id
    )
    return SuccessResponse(
        data=[ProductFormulaResponse.model_validate(f) for f in formulas]
    )


@router.post(
    "/products/{product_id}/formulas",
    response_model=SuccessResponse[ProductFormulaWithItems],
    status_code=status.HTTP_201_CREATED,
    summary="Create product formula",
)
def create_formula(
    product_id: str,
    payload: ProductFormulaCreate,
    current_user: User = Depends(require_permission("formulas.create")),
    db: Session = Depends(get_db),
):
    """Create a new formula version for a product."""
    items = [item.model_dump() for item in payload.items]
    formula = product_service.create_formula(
        db,
        organization_id=current_user.organization_id,
        product_id=product_id,
        name=payload.name,
        output_quantity=payload.output_quantity,
        output_unit_id=payload.output_unit_id,
        items=items,
        notes=payload.notes,
    )

    formula_items = product_service.get_formula_items(db, formula.id)
    data = ProductFormulaWithItems.model_validate(formula)
    data.items = [FormulaItemResponse.model_validate(i) for i in formula_items]

    return SuccessResponse(data=data)


@router.get(
    "/formulas/{formula_id}",
    response_model=SuccessResponse[ProductFormulaWithItems],
    summary="Get formula",
)
def get_formula(
    formula_id: str,
    current_user: User = Depends(require_permission("formulas.read")),
    db: Session = Depends(get_db),
):
    """Get formula by ID with items."""
    formula = product_service.get_formula(
        db, formula_id, current_user.organization_id
    )
    items = product_service.get_formula_items(db, formula.id)

    data = ProductFormulaWithItems.model_validate(formula)
    data.items = [FormulaItemResponse.model_validate(i) for i in items]

    return SuccessResponse(data=data)


@router.post(
    "/formulas/{formula_id}/approve",
    response_model=SuccessResponse[ProductFormulaResponse],
    summary="Approve formula",
)
def approve_formula(
    formula_id: str,
    current_user: User = Depends(require_permission("formulas.approve")),
    db: Session = Depends(get_db),
):
    """Approve a formula (draft -> active)."""
    formula = product_service.get_formula(
        db, formula_id, current_user.organization_id
    )
    formula = product_service.approve_formula(db, formula, current_user.id)
    return SuccessResponse(data=ProductFormulaResponse.model_validate(formula))
  
