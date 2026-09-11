"""
Nexora Roles & Permissions API Endpoints
"""

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from src.api.dependencies import get_current_active_user, require_permission
from src.core.database import get_db
from src.models.user import User
from src.schemas.common import MessageResponse, PaginatedResponse, PaginationMeta, SuccessResponse
from src.schemas.role import (
    AssignPermissionsRequest,
    PermissionResponse,
    RoleCreate,
    RoleResponse,
    RoleUpdate,
    RoleWithPermissions,
)
from src.services.role_service import role_service

router = APIRouter(tags=["Roles & Permissions"])


# ==========================================
# Permissions
# ==========================================

@router.get(
    "/permissions",
    response_model=SuccessResponse[list[PermissionResponse]],
    summary="List all permissions",
)
def list_permissions(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """List all available permissions in the system."""
    permissions = role_service.list_all_permissions(db)
    return SuccessResponse(
        data=[PermissionResponse.model_validate(p) for p in permissions]
    )


# ==========================================
# Roles
# ==========================================

@router.get(
    "/roles",
    response_model=PaginatedResponse[RoleResponse],
    summary="List roles",
)
def list_roles(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    search: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: User = Depends(require_permission("roles.read")),
    db: Session = Depends(get_db),
):
    """List roles in the organization."""
    roles, total = role_service.list_roles(
        db,
        organization_id=current_user.organization_id,
        page=page,
        page_size=page_size,
        search=search,
        status=status_filter,
    )

    total_pages = (total + page_size - 1) // page_size

    return PaginatedResponse(
        data=[RoleResponse.model_validate(r) for r in roles],
        meta=PaginationMeta(
            page=page,
            page_size=page_size,
            total=total,
            total_pages=total_pages,
        ),
    )


@router.get(
    "/roles/{role_id}",
    response_model=SuccessResponse[RoleWithPermissions],
    summary="Get role by ID",
)
def get_role(
    role_id: str,
    current_user: User = Depends(require_permission("roles.read")),
    db: Session = Depends(get_db),
):
    """Get a role with its permissions."""
    role = role_service.get_role(db, role_id, current_user.organization_id)
    permissions = role_service.get_role_permissions(db, role)

    data = RoleWithPermissions.model_validate(role)
    data.permissions = [PermissionResponse.model_validate(p) for p in permissions]

    return SuccessResponse(data=data)


@router.post(
    "/roles",
    response_model=SuccessResponse[RoleResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create role",
)
def create_role(
    payload: RoleCreate,
    current_user: User = Depends(require_permission("roles.create")),
    db: Session = Depends(get_db),
):
    """Create a new role."""
    role = role_service.create_role(
        db,
        organization_id=current_user.organization_id,
        name=payload.name,
        description=payload.description,
        permission_ids=payload.permission_ids,
    )
    return SuccessResponse(data=RoleResponse.model_validate(role))


@router.patch(
    "/roles/{role_id}",
    response_model=SuccessResponse[RoleResponse],
    summary="Update role",
)
def update_role(
    role_id: str,
    payload: RoleUpdate,
    current_user: User = Depends(require_permission("roles.update")),
    db: Session = Depends(get_db),
):
    """Update role details."""
    role = role_service.get_role(db, role_id, current_user.organization_id)
    updates = payload.model_dump(exclude_unset=True)
    role = role_service.update_role(
        db, role, current_user.organization_id, **updates
    )
    return SuccessResponse(data=RoleResponse.model_validate(role))


@router.delete(
    "/roles/{role_id}",
    response_model=MessageResponse,
    summary="Delete role",
)
def delete_role(
    role_id: str,
    current_user: User = Depends(require_permission("roles.delete")),
    db: Session = Depends(get_db),
):
    """Delete a role."""
    role = role_service.get_role(db, role_id, current_user.organization_id)
    role_service.delete_role(db, role)
    return MessageResponse(message="Role deleted successfully")


@router.post(
    "/roles/{role_id}/permissions",
    response_model=SuccessResponse[RoleWithPermissions],
    summary="Assign permissions to role",
)
def assign_permissions(
    role_id: str,
    payload: AssignPermissionsRequest,
    current_user: User = Depends(require_permission("roles.update")),
    db: Session = Depends(get_db),
):
    """Assign permissions to a role (replaces existing permissions)."""
    role = role_service.get_role(db, role_id, current_user.organization_id)
    role = role_service.assign_permissions(db, role, payload.permission_ids)

    permissions = role_service.get_role_permissions(db, role)
    data = RoleWithPermissions.model_validate(role)
    data.permissions = [PermissionResponse.model_validate(p) for p in permissions]

    return SuccessResponse(data=data)
  
