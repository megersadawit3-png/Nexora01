"""
Nexora User Schemas
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class UserBase(BaseModel):
    """Base user fields."""

    username: str = Field(..., min_length=3, max_length=100)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=50)
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)


class UserCreate(UserBase):
    """Schema for creating a user."""

    password: str = Field(..., min_length=8, max_length=128)
    branch_id: Optional[str] = None
    department_id: Optional[str] = None
    role_ids: list[str] = Field(default_factory=list)
    is_superuser: bool = False


class UserUpdate(BaseModel):
    """Schema for updating a user."""

    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=50)
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    branch_id: Optional[str] = None
    department_id: Optional[str] = None
    status: Optional[str] = None


class UserResponse(BaseModel):
    """User response schema."""

    id: str
    organization_id: str
    branch_id: Optional[str] = None
    department_id: Optional[str] = None
    username: str
    email: Optional[str] = None
    phone: Optional[str] = None
    first_name: str
    last_name: str
    status: str
    is_superuser: bool
    email_verified: bool
    phone_verified: bool
    last_login_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class UserWithRoles(UserResponse):
    """User with roles and permissions."""

    roles: list[str] = Field(default_factory=list)
    permissions: list[str] = Field(default_factory=list)
