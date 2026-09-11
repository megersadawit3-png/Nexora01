"""
Nexora Users API Endpoints
"""

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from src.api.dependencies import get_current_active_user, require_permission
from src.core.database import get_db
from src.models.user import User
from src.schemas.common import MessageResponse, PaginatedResponse, PaginationMeta, SuccessResponse
from src.schemas.user import UserCreate, UserResponse, UserUpdate
from src.services.user_service import user_service

router = APIRouter(prefix="/users", tags=["Users"])


@router.get(
    "",
    response_model=PaginatedResponse[UserResponse],
    summary="List users",
)
def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    search: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    branch_id: Optional[str] = None,
    department_id: Optional[str] = None,
    current_user: User = Depends(require_permission("users.read")),
    db: Session = Depends(get_db),
):
    """List users in the organization."""
    users, total = user_service.list_users(
        db,
        organization_id=current_user.organization_id,
        page=page,
        page_size=page_size,
        search=search,
        status=status_filter,
        branch_id=branch_id,
        department_id=department_id,
    )

    total_pages = (total + page_size - 1) // page_size

    return PaginatedResponse(
        data=[UserResponse.model_validate(u) for u in users],
        meta=PaginationMeta(
            page=page,
            page_size=page_size,
            total=total,
            total_pages=total_pages,
        ),
    )


@router.get(
    "/{user_id}",
    response_model=SuccessResponse[UserResponse],
    summary="Get user by ID",
)
def get_user(
    user_id: str,
    current_user: User = Depends(require_permission("users.read")),
    db: Session = Depends(get_db),
):
    """Get a user by ID."""
    user = user_service.get_user(db, user_id, current_user.organization_id)
    return SuccessResponse(data=UserResponse.model_validate(user))


@router.post(
    "",
    response_model=SuccessResponse[UserResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create user",
)
def create_user(
    payload: UserCreate,
    current_user: User = Depends(require_permission("users.create")),
    db: Session = Depends(get_db),
):
    """Create a new user."""
    user = user_service.create_user(
        db,
        organization_id=current_user.organization_id,
        username=payload.username,
        email=payload.email,
        password=payload.password,
        first_name=payload.first_name,
        last_name=payload.last_name,
        phone=payload.phone,
        branch_id=payload.branch_id,
        department_id=payload.department_id,
        role_ids=payload.role_ids,
        is_superuser=payload.is_superuser,
    )
    return SuccessResponse(data=UserResponse.model_validate(user))


@router.patch(
    "/{user_id}",
    response_model=SuccessResponse[UserResponse],
    summary="Update user",
)
def update_user(
    user_id: str,
    payload: UserUpdate,
    current_user: User = Depends(require_permission("users.update")),
    db: Session = Depends(get_db),
):
    """Update user details."""
    user = user_service.get_user(db, user_id, current_user.organization_id)
    updates = payload.model_dump(exclude_unset=True)
    user = user_service.update_user(
        db, user, current_user.organization_id, **updates
    )
    return SuccessResponse(data=UserResponse.model_validate(user))


@router.delete(
    "/{user_id}",
    response_model=MessageResponse,
    summary="Deactivate user",
)
def deactivate_user(
    user_id: str,
    current_user: User = Depends(require_permission("users.delete")),
    db: Session = Depends(get_db),
):
    """Deactivate a user (soft delete)."""
    user = user_service.get_user(db, user_id, current_user.organization_id)
    user_service.deactivate_user(db, user, current_user)
    return MessageResponse(message="User deactivated successfully")
