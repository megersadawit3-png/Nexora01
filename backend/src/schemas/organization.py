"""
Nexora Organization, Branch & Department Schemas
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


# ==========================================
# Organization
# ==========================================

class OrganizationUpdate(BaseModel):
    """Schema for updating organization."""

    name: Optional[str] = Field(None, min_length=1, max_length=200)
    legal_name: Optional[str] = Field(None, max_length=200)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=50)
    address: Optional[str] = None
    country: Optional[str] = Field(None, max_length=100)
    timezone: Optional[str] = Field(None, max_length=50)
    currency: Optional[str] = Field(None, max_length=10)


class OrganizationResponse(BaseModel):
    """Organization response schema."""

    id: str
    name: str
    legal_name: Optional[str] = None
    code: str
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    country: Optional[str] = None
    timezone: str
    currency: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ==========================================
# Branch
# ==========================================

class BranchBase(BaseModel):
    """Base branch fields."""

    name: str = Field(..., min_length=1, max_length=200)
    code: str = Field(..., min_length=1, max_length=50)
    address: Optional[str] = None
    phone: Optional[str] = Field(None, max_length=50)


class BranchCreate(BranchBase):
    """Schema for creating a branch."""


class BranchUpdate(BaseModel):
    """Schema for updating a branch."""

    name: Optional[str] = Field(None, min_length=1, max_length=200)
    address: Optional[str] = None
    phone: Optional[str] = Field(None, max_length=50)
    status: Optional[str] = None


class BranchResponse(BaseModel):
    """Branch response schema."""

    id: str
    organization_id: str
    name: str
    code: str
    address: Optional[str] = None
    phone: Optional[str] = None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ==========================================
# Department
# ==========================================

class DepartmentBase(BaseModel):
    """Base department fields."""

    name: str = Field(..., min_length=1, max_length=200)
    code: str = Field(..., min_length=1, max_length=50)
    description: Optional[str] = None


class DepartmentCreate(DepartmentBase):
    """Schema for creating a department."""

    branch_id: Optional[str] = None
    parent_department_id: Optional[str] = None


class DepartmentUpdate(BaseModel):
    """Schema for updating a department."""

    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    branch_id: Optional[str] = None
    parent_department_id: Optional[str] = None
    status: Optional[str] = None


class DepartmentResponse(BaseModel):
    """Department response schema."""

    id: str
    organization_id: str
    branch_id: Optional[str] = None
    parent_department_id: Optional[str] = None
    name: str
    code: str
    description: Optional[str] = None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DepartmentTreeNode(DepartmentResponse):
    """Department with children for tree view."""

    children: list["DepartmentTreeNode"] = Field(default_factory=list)


# ==========================================
# Organization Structure
# ==========================================

class OrganizationStructure(BaseModel):
    """Full organization structure."""

    organization: OrganizationResponse
    branches: list[BranchResponse] = Field(default_factory=list)
    departments: list[DepartmentResponse] = Field(default_factory=list)
  
