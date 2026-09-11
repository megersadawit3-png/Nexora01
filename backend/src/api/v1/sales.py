"""
Nexora Sales API Endpoints
Customers and Sales Orders.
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
from src.schemas.sales import (
    CustomerCreate,
    CustomerResponse,
    CustomerUpdate,
    SalesOrderCreate,
    SalesOrderItemResponse,
    SalesOrderResponse,
    SalesOrderUpdate,
    SalesOrderWithItems,
)
from src.services.sales_service import sales_service

router = APIRouter(tags=["Sales"])


def _to_order_response(db: Session, order) -> SalesOrderWithItems:
    """Helper: convert order to response with items."""
    items = sales_service.get_order_items(db, order.id)
    data = SalesOrderWithItems.model_validate(order)
    data.items = [SalesOrderItemResponse.model_validate(i) for i in items]
    return data


# ==========================================
# Customers
# ==========================================

@router.get(
    "/customers",
    response_model=PaginatedResponse[CustomerResponse],
    summary="List customers",
)
def list_customers(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    search: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: User = Depends(require_permission("customers.read")),
    db: Session = Depends(get_db),
):
    """List customers in the organization."""
    customers, total = sales_service.list_customers(
        db,
        organization_id=current_user.organization_id,
        page=page,
        page_size=page_size,
        search=search,
        status=status_filter,
    )
    total_pages = (total + page_size - 1) // page_size

    return PaginatedResponse(
        data=[CustomerResponse.model_validate(c) for c in customers],
        meta=PaginationMeta(
            page=page,
            page_size=page_size,
            total=total,
            total_pages=total_pages,
        ),
    )


@router.post(
    "/customers",
    response_model=SuccessResponse[CustomerResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create customer",
)
def create_customer(
    payload: CustomerCreate,
    current_user: User = Depends(require_permission("customers.create")),
    db: Session = Depends(get_db),
):
    """Create a new customer."""
    customer = sales_service.create_customer(
        db,
        organization_id=current_user.organization_id,
        code=payload.code,
        name=payload.name,
        contact_person=payload.contact_person,
        phone=payload.phone,
        email=payload.email,
        address=payload.address,
        tax_id=payload.tax_id,
        credit_limit=payload.credit_limit,
        payment_terms=payload.payment_terms,
    )
    return SuccessResponse(data=CustomerResponse.model_validate(customer))


@router.get(
    "/customers/{customer_id}",
    response_model=SuccessResponse[CustomerResponse],
    summary="Get customer",
)
def get_customer(
    customer_id: str,
    current_user: User = Depends(require_permission("customers.read")),
    db: Session = Depends(get_db),
):
    """Get customer by ID."""
    customer = sales_service.get_customer(
        db, customer_id, current_user.organization_id
    )
    return SuccessResponse(data=CustomerResponse.model_validate(customer))


@router.patch(
    "/customers/{customer_id}",
    response_model=SuccessResponse[CustomerResponse],
    summary="Update customer",
)
def update_customer(
    customer_id: str,
    payload: CustomerUpdate,
    current_user: User = Depends(require_permission("customers.update")),
    db: Session = Depends(get_db),
):
    """Update customer details."""
    customer = sales_service.get_customer(
        db, customer_id, current_user.organization_id
    )
    updates = payload.model_dump(exclude_unset=True)
    customer = sales_service.update_customer(db, customer, **updates)
    return SuccessResponse(data=CustomerResponse.model_validate(customer))


@router.delete(
    "/customers/{customer_id}",
    response_model=MessageResponse,
    summary="Deactivate customer",
)
def deactivate_customer(
    customer_id: str,
    current_user: User = Depends(require_permission("customers.delete")),
    db: Session = Depends(get_db),
):
    """Deactivate a customer."""
    customer = sales_service.get_customer(
        db, customer_id, current_user.organization_id
    )
    sales_service.deactivate_customer(db, customer)
    return MessageResponse(message="Customer deactivated successfully")


# ==========================================
# Sales Orders
# ==========================================

@router.get(
    "/sales-orders",
    response_model=PaginatedResponse[SalesOrderResponse],
    summary="List sales orders",
)
def list_orders(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    status_filter: Optional[str] = Query(None, alias="status"),
    customer_id: Optional[str] = None,
    warehouse_id: Optional[str] = None,
    current_user: User = Depends(require_permission("sales.read")),
    db: Session = Depends(get_db),
):
    """List sales orders with filters."""
    orders, total = sales_service.list_orders(
        db,
        organization_id=current_user.organization_id,
        page=page,
        page_size=page_size,
        status=status_filter,
        customer_id=customer_id,
        warehouse_id=warehouse_id,
    )
    total_pages = (total + page_size - 1) // page_size

    return PaginatedResponse(
        data=[SalesOrderResponse.model_validate(o) for o in orders],
        meta=PaginationMeta(
            page=page,
            page_size=page_size,
            total=total,
            total_pages=total_pages,
        ),
    )


@router.post(
    "/sales-orders",
    response_model=SuccessResponse[SalesOrderWithItems],
    status_code=status.HTTP_201_CREATED,
    summary="Create sales order",
)
def create_order(
    payload: SalesOrderCreate,
    current_user: User = Depends(require_permission("sales.create")),
    db: Session = Depends(get_db),
):
    """Create a new sales order (draft)."""
    items = [item.model_dump() for item in payload.items]
    order = sales_service.create_order(
        db,
        organization_id=current_user.organization_id,
        warehouse_id=payload.warehouse_id,
        items=items,
        customer_id=payload.customer_id,
        discount=payload.discount,
        tax=payload.tax,
        notes=payload.notes,
        created_by=current_user.id,
    )
    return SuccessResponse(data=_to_order_response(db, order))


@router.get(
    "/sales-orders/{order_id}",
    response_model=SuccessResponse[SalesOrderWithItems],
    summary="Get sales order",
)
def get_order(
    order_id: str,
    current_user: User = Depends(require_permission("sales.read")),
    db: Session = Depends(get_db),
):
    """Get sales order by ID with items."""
    order = sales_service.get_order(
        db, order_id, current_user.organization_id
    )
    return SuccessResponse(data=_to_order_response(db, order))


@router.patch(
    "/sales-orders/{order_id}",
    response_model=SuccessResponse[SalesOrderWithItems],
    summary="Update sales order (draft only)",
)
def update_order(
    order_id: str,
    payload: SalesOrderUpdate,
    current_user: User = Depends(require_permission("sales.update")),
    db: Session = Depends(get_db),
):
    """Update a sales order (draft only)."""
    order = sales_service.get_order(
        db, order_id, current_user.organization_id
    )
    updates = payload.model_dump(exclude_unset=True)
    order = sales_service.update_order(
        db, order, current_user.organization_id, **updates
    )
    return SuccessResponse(data=_to_order_response(db, order))


@router.post(
    "/sales-orders/{order_id}/confirm",
    response_model=SuccessResponse[SalesOrderResponse],
    summary="Confirm sales order",
)
def confirm_order(
    order_id: str,
    current_user: User = Depends(require_permission("sales.confirm")),
    db: Session = Depends(get_db),
):
    """Confirm a sales order (validates stock)."""
    order = sales_service.get_order(
        db, order_id, current_user.organization_id
    )
    order = sales_service.confirm_order(db, order, current_user.id)
    return SuccessResponse(data=SalesOrderResponse.model_validate(order))


@router.post(
    "/sales-orders/{order_id}/complete",
    response_model=SuccessResponse[SalesOrderWithItems],
    summary="Complete sales order",
)
def complete_order(
    order_id: str,
    current_user: User = Depends(require_permission("sales.complete")),
    db: Session = Depends(get_db),
):
    """Complete a sales order (deducts stock)."""
    order = sales_service.get_order(
        db, order_id, current_user.organization_id
    )
    order = sales_service.complete_order(db, order, current_user.id)
    return SuccessResponse(data=_to_order_response(db, order))


@router.post(
    "/sales-orders/{order_id}/cancel",
    response_model=MessageResponse,
    summary="Cancel sales order",
)
def cancel_order(
    order_id: str,
    current_user: User = Depends(require_permission("sales.cancel")),
    db: Session = Depends(get_db),
):
    """Cancel a sales order."""
    order = sales_service.get_order(
        db, order_id, current_user.organization_id
    )
    sales_service.cancel_order(db, order)
    return MessageResponse(message="Sales order cancelled successfully")


# ==========================================
# Customer Sales History
# ==========================================

@router.get(
    "/customers/{customer_id}/sales-orders",
    response_model=PaginatedResponse[SalesOrderResponse],
    summary="Get customer sales history",
)
def get_customer_sales(
    customer_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    current_user: User = Depends(require_permission("sales.read")),
    db: Session = Depends(get_db),
):
    """Get sales orders for a specific customer."""
    sales_service.get_customer(db, customer_id, current_user.organization_id)

    orders, total = sales_service.list_orders(
        db,
        organization_id=current_user.organization_id,
        page=page,
        page_size=page_size,
        customer_id=customer_id,
    )
    total_pages = (total + page_size - 1) // page_size

    return PaginatedResponse(
        data=[SalesOrderResponse.model_validate(o) for o in orders],
        meta=PaginationMeta(
            page=page,
            page_size=page_size,
            total=total,
            total_pages=total_pages,
        ),
    )
  
