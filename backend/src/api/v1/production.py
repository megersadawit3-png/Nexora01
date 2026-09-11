"""
Nexora Production API Endpoints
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
from src.schemas.production import (
    ConsumeMaterialsRequest,
    MaterialRequirement,
    ProductionMaterialResponse,
    ProductionOrderComplete,
    ProductionOrderCreate,
    ProductionOrderResponse,
    ProductionOrderUpdate,
    ProductionOrderWithMaterials,
)
from src.services.production_service import production_service

router = APIRouter(prefix="/production-orders", tags=["Production"])


def _to_response_with_materials(
    db: Session, order
) -> ProductionOrderWithMaterials:
    """Helper: convert order to response with materials."""
    materials = production_service.get_order_materials(db, order.id)
    data = ProductionOrderWithMaterials.model_validate(order)
    data.materials = [
        ProductionMaterialResponse.model_validate(m) for m in materials
    ]
    return data


@router.get(
    "",
    response_model=PaginatedResponse[ProductionOrderResponse],
    summary="List production orders",
)
def list_orders(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    status_filter: Optional[str] = Query(None, alias="status"),
    product_id: Optional[str] = None,
    warehouse_id: Optional[str] = None,
    grn_number: Optional[str] = None,
    current_user: User = Depends(require_permission("production.read")),
    db: Session = Depends(get_db),
):
    """List production orders with filters."""
    orders, total = production_service.list_orders(
        db,
        organization_id=current_user.organization_id,
        page=page,
        page_size=page_size,
        status=status_filter,
        product_id=product_id,
        warehouse_id=warehouse_id,
        grn_number=grn_number,
    )
    total_pages = (total + page_size - 1) // page_size

    return PaginatedResponse(
        data=[ProductionOrderResponse.model_validate(o) for o in orders],
        meta=PaginationMeta(
            page=page,
            page_size=page_size,
            total=total,
            total_pages=total_pages,
        ),
    )


@router.post(
    "",
    response_model=SuccessResponse[ProductionOrderWithMaterials],
    status_code=status.HTTP_201_CREATED,
    summary="Create production order",
)
def create_order(
    payload: ProductionOrderCreate,
    current_user: User = Depends(require_permission("production.create")),
    db: Session = Depends(get_db),
):
    """Create a new production order."""
    order = production_service.create_order(
        db,
        organization_id=current_user.organization_id,
        product_id=payload.product_id,
        formula_id=payload.formula_id,
        planned_quantity=payload.planned_quantity,
        warehouse_id=payload.warehouse_id,
        output_unit_id=payload.output_unit_id,
        grn_number=payload.grn_number,
        notes=payload.notes,
        created_by=current_user.id,
    )
    return SuccessResponse(data=_to_response_with_materials(db, order))


@router.get(
    "/{order_id}",
    response_model=SuccessResponse[ProductionOrderWithMaterials],
    summary="Get production order",
)
def get_order(
    order_id: str,
    current_user: User = Depends(require_permission("production.read")),
    db: Session = Depends(get_db),
):
    """Get production order by ID with materials."""
    order = production_service.get_order(
        db, order_id, current_user.organization_id
    )
    return SuccessResponse(data=_to_response_with_materials(db, order))


@router.patch(
    "/{order_id}",
    response_model=SuccessResponse[ProductionOrderWithMaterials],
    summary="Update production order (draft only)",
)
def update_order(
    order_id: str,
    payload: ProductionOrderUpdate,
    current_user: User = Depends(require_permission("production.update")),
    db: Session = Depends(get_db),
):
    """Update a production order (only allowed in draft status)."""
    order = production_service.get_order(
        db, order_id, current_user.organization_id
    )
    updates = payload.model_dump(exclude_unset=True)
    order = production_service.update_order(
        db, order, current_user.organization_id, **updates
    )
    return SuccessResponse(data=_to_response_with_materials(db, order))


@router.get(
    "/{order_id}/materials",
    response_model=SuccessResponse[list[MaterialRequirement]],
    summary="Get material requirements",
)
def get_materials(
    order_id: str,
    current_user: User = Depends(require_permission("production.read")),
    db: Session = Depends(get_db),
):
    """Get material requirements and availability for a production order."""
    order = production_service.get_order(
        db, order_id, current_user.organization_id
    )
    requirements = production_service.get_material_requirements(db, order)
    return SuccessResponse(
        data=[MaterialRequirement(**r) for r in requirements]
    )


@router.post(
    "/{order_id}/approve",
    response_model=SuccessResponse[ProductionOrderResponse],
    summary="Approve production order",
)
def approve_order(
    order_id: str,
    current_user: User = Depends(require_permission("production.approve")),
    db: Session = Depends(get_db),
):
    """Approve a draft production order."""
    order = production_service.get_order(
        db, order_id, current_user.organization_id
    )
    order = production_service.approve_order(db, order, current_user.id)
    return SuccessResponse(data=ProductionOrderResponse.model_validate(order))


@router.post(
    "/{order_id}/start",
    response_model=SuccessResponse[ProductionOrderResponse],
    summary="Start production",
)
def start_order(
    order_id: str,
    current_user: User = Depends(require_permission("production.start")),
    db: Session = Depends(get_db),
):
    """Start production (approved -> in_production)."""
    order = production_service.get_order(
        db, order_id, current_user.organization_id
    )
    order = production_service.start_order(db, order)
    return SuccessResponse(data=ProductionOrderResponse.model_validate(order))


@router.post(
    "/{order_id}/consume-materials",
    response_model=SuccessResponse[ProductionOrderWithMaterials],
    summary="Consume materials",
)
def consume_materials(
    order_id: str,
    payload: ConsumeMaterialsRequest,
    current_user: User = Depends(require_permission("production.consume")),
    db: Session = Depends(get_db),
):
    """Consume materials for a production order (deducts stock)."""
    order = production_service.get_order(
        db, order_id, current_user.organization_id
    )
    items = [item.model_dump() for item in payload.items]
    order = production_service.consume_materials(
        db, order, items, created_by=current_user.id
    )
    return SuccessResponse(data=_to_response_with_materials(db, order))


@router.post(
    "/{order_id}/complete",
    response_model=SuccessResponse[ProductionOrderWithMaterials],
    summary="Complete production",
)
def complete_order(
    order_id: str,
    payload: ProductionOrderComplete,
    current_user: User = Depends(require_permission("production.complete")),
    db: Session = Depends(get_db),
):
    """Complete a production order (adds finished product to stock)."""
    order = production_service.get_order(
        db, order_id, current_user.organization_id
    )
    order = production_service.complete_order(
        db,
        order,
        actual_quantity=payload.actual_quantity,
        waste_quantity=payload.waste_quantity,
        grn_number=payload.grn_number,
        completed_by=current_user.id,
        notes=payload.notes,
    )
    return SuccessResponse(data=_to_response_with_materials(db, order))


@router.post(
    "/{order_id}/cancel",
    response_model=MessageResponse,
    summary="Cancel production order",
)
def cancel_order(
    order_id: str,
    current_user: User = Depends(require_permission("production.cancel")),
    db: Session = Depends(get_db),
):
    """Cancel a production order (draft or approved only)."""
    order = production_service.get_order(
        db, order_id, current_user.organization_id
    )
    production_service.cancel_order(db, order)
    return MessageResponse(message="Production order cancelled successfully")
  
