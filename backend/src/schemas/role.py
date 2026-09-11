"""
Nexora Role & Permission Schemas
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class PermissionResponse(BaseModel):
    """Permission response schema."""

    id: str
    code: str
    name: str
    description: Optional[str] = None
    module: str

    model_config = {"from_attributes": True}


class RoleBase(BaseModel):
    """Base role fields."""

    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None


class RoleCreate(RoleBase):
    """Schema for creating a role."""

    permission_ids: list[str] = Field(default_factory=list)


class RoleUpdate(BaseModel):
    """Schema for updating a role."""

    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    status: Optional[str] = None


class RoleResponse(BaseModel):
    """Role response schema."""

    id: str
    organization_id: str
    name: str
    description: Optional[str] = None
    is_system: bool
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class RoleWithPermissions(RoleResponse):
    """Role with permissions list."""

    permissions: list[PermissionResponse] = Field(default_factory=list)


class AssignPermissionsRequest(BaseModel):
    """Request to assign permissions to a role."""

    permission_ids: list[str] = Field(default_factory=list)


class AssignRolesRequest(BaseModel):
    """Request to assign roles to a user."""

    role_ids: list[str] = Field(default_factory=list)
  
