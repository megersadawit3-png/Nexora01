"""
Nexora Organization, Branch & Department API Endpoints
"""

from typing import Optional

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from src.api.dependencies import get_current_active_user, require_permission
from src.core.database import get_db
from src.models.user import User
from src.schemas.common import MessageResponse, SuccessResponse
from src.schemas.organization import (
    BranchCreate,
    BranchResponse,
    BranchUpdate,
    DepartmentCreate,
    DepartmentResponse,
    DepartmentUpdate,
    OrganizationResponse,
    OrganizationStructure,
    OrganizationUpdate,
)
from src.services.organization_service import organization_service

router = APIRouter(tags=["Organization"])


# ==========================================
# Organization
# ==========================================

@router.get(
    "/organizations/{organization_id}",
    response_model=SuccessResponse[OrganizationResponse],
    summary="Get organization",
)
def get_organization(
    organization_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Get organization details."""
    if current_user.organization_id != organization_id:
        from src.core.exceptions import AuthorizationError

        raise AuthorizationError("Access denied to this organization")

    org = organization_service.get_organization(db, organization_id)
    return SuccessResponse(data=OrganizationResponse.model_validate(org))


@router.patch(
    "/organizations/{organization_id}",
    response_model=SuccessResponse[OrganizationResponse],
    summary="Update organization",
)
def update_organization(
    organization_id: str,
    payload: OrganizationUpdate,
    current_user: User = Depends(require_permission("organizations.update")),
    db: Session = Depends(get_db),
):
    """Update organization details."""
    if current_user.organization_id != organization_id:
        from src.core.exceptions import AuthorizationError

        raise AuthorizationError("Access denied to this organization")

    updates = payload.model_dump(exclude_unset=True)
    org = organization_service.update_organization(db, organization_id, **updates)
    return SuccessResponse(data=OrganizationResponse.model_validate(org))


# ==========================================
# Branches
# ==========================================

@router.get(
    "/branches",
    response_model=SuccessResponse[list[BranchResponse]],
    summary="List branches",
)
def list_branches(
    search: Optional[str] = None,
    status_filter: Optional[str] = None,
    current_user: User = Depends(require_permission("branches.read")),
    db: Session = Depends(get_db),
):
    """List all branches in the organization."""
    branches = organization_service.list_branches(
        db,
        organization_id=current_user.organization_id,
        search=search,
        status=status_filter,
    )
    return SuccessResponse(
        data=[BranchResponse.model_validate(b) for b in branches]
    )


@router.post(
    "/branches",
    response_model=SuccessResponse[BranchResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create branch",
)
def create_branch(
    payload: BranchCreate,
    current_user: User = Depends(require_permission("branches.manage")),
    db: Session = Depends(get_db),
):
    """Create a new branch."""
    branch = organization_service.create_branch(
        db,
        organization_id=current_user.organization_id,
        name=payload.name,
        code=payload.code,
        address=payload.address,
        phone=payload.phone,
    )
    return SuccessResponse(data=BranchResponse.model_validate(branch))


@router.get(
    "/branches/{branch_id}",
    response_model=SuccessResponse[BranchResponse],
    summary="Get branch",
)
def get_branch(
    branch_id: str,
    current_user: User = Depends(require_permission("branches.read")),
    db: Session = Depends(get_db),
):
    """Get branch by ID."""
    branch = organization_service.get_branch(
        db, branch_id, current_user.organization_id
    )
    return SuccessResponse(data=BranchResponse.model_validate(branch))


@router.patch(
    "/branches/{branch_id}",
    response_model=SuccessResponse[BranchResponse],
    summary="Update branch",
)
def update_branch(
    branch_id: str,
    payload: BranchUpdate,
    current_user: User = Depends(require_permission("branches.manage")),
    db: Session = Depends(get_db),
):
    """Update branch details."""
    branch = organization_service.get_branch(
        db, branch_id, current_user.organization_id
    )
    updates = payload.model_dump(exclude_unset=True)
    branch = organization_service.update_branch(db, branch, **updates)
    return SuccessResponse(data=BranchResponse.model_validate(branch))


@router.delete(
    "/branches/{branch_id}",
    response_model=MessageResponse,
    summary="Deactivate branch",
)
def deactivate_branch(
    branch_id: str,
    current_user: User = Depends(require_permission("branches.manage")),
    db: Session = Depends(get_db),
):
    """Deactivate a branch."""
    branch = organization_service.get_branch(
        db, branch_id, current_user.organization_id
    )
    organization_service.deactivate_branch(db, branch)
    return MessageResponse(message="Branch deactivated successfully")


# ==========================================
# Departments
# ==========================================

@router.get(
    "/departments",
    response_model=SuccessResponse[list[DepartmentResponse]],
    summary="List departments",
)
def list_departments(
    branch_id: Optional[str] = None,
    search: Optional[str] = None,
    status_filter: Optional[str] = None,
    current_user: User = Depends(require_permission("departments.read")),
    db: Session = Depends(get_db),
):
    """List all departments in the organization."""
    departments = organization_service.list_departments(
        db,
        organization_id=current_user.organization_id,
        branch_id=branch_id,
        search=search,
        status=status_filter,
    )
    return SuccessResponse(
        data=[DepartmentResponse.model_validate(d) for d in departments]
    )


@router.post(
    "/departments",
    response_model=SuccessResponse[DepartmentResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create department",
)
def create_department(
    payload: DepartmentCreate,
    current_user: User = Depends(require_permission("departments.manage")),
    db: Session = Depends(get_db),
):
    """Create a new department."""
    dept = organization_service.create_department(
        db,
        organization_id=current_user.organization_id,
        name=payload.name,
        code=payload.code,
        description=payload.description,
        branch_id=payload.branch_id,
        parent_department_id=payload.parent_department_id,
    )
    return SuccessResponse(data=DepartmentResponse.model_validate(dept))


@router.get(
    "/departments/{department_id}",
    response_model=SuccessResponse[DepartmentResponse],
    summary="Get department",
)
def get_department(
    department_id: str,
    current_user: User = Depends(require_permission("departments.read")),
    db: Session = Depends(get_db),
):
    """Get department by ID."""
    dept = organization_service.get_department(
        db, department_id, current_user.organization_id
    )
    return SuccessResponse(data=DepartmentResponse.model_validate(dept))


@router.patch(
    "/departments/{department_id}",
    response_model=SuccessResponse[DepartmentResponse],
    summary="Update department",
)
def update_department(
    department_id: str,
    payload: DepartmentUpdate,
    current_user: User = Depends(require_permission("departments.manage")),
    db: Session = Depends(get_db),
):
    """Update department details."""
    dept = organization_service.get_department(
        db, department_id, current_user.organization_id
    )
    updates = payload.model_dump(exclude_unset=True)
    dept = organization_service.update_department(
        db, dept, current_user.organization_id, **updates
    )
    return SuccessResponse(data=DepartmentResponse.model_validate(dept))


@router.delete(
    "/departments/{department_id}",
    response_model=MessageResponse,
    summary="Deactivate department",
)
def deactivate_department(
    department_id: str,
    current_user: User = Depends(require_permission("departments.manage")),
    db: Session = Depends(get_db),
):
    """Deactivate a department."""
    dept = organization_service.get_department(
        db, department_id, current_user.organization_id
    )
    organization_service.deactivate_department(db, dept)
    return MessageResponse(message="Department deactivated successfully")


# ==========================================
# Organization Structure
# ==========================================

@router.get(
    "/organization/structure",
    response_model=SuccessResponse[OrganizationStructure],
    summary="Get organization structure",
)
def get_organization_structure(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Get full organization structure (branches and departments)."""
    org = organization_service.get_organization(db, current_user.organization_id)
    branches = organization_service.list_branches(
        db, current_user.organization_id, status="active"
    )
    departments = organization_service.list_departments(
        db, current_user.organization_id, status="active"
    )

    return SuccessResponse(
        data=OrganizationStructure(
            organization=OrganizationResponse.model_validate(org),
            branches=[BranchResponse.model_validate(b) for b in branches],
            departments=[DepartmentResponse.model_validate(d) for d in departments],
        )
    )
