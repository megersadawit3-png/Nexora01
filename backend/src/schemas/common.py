"""
Nexora Common Schemas
Standard response wrappers used across all API endpoints.
"""

from typing import Any, Generic, Optional, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class SuccessResponse(BaseModel, Generic[T]):
    """Standard successful response."""

    success: bool = True
    data: Optional[T] = None
    meta: Optional[dict[str, Any]] = None


class ErrorDetail(BaseModel):
    """Error detail structure."""

    code: str
    message: str
    details: Optional[dict[str, Any]] = Field(default_factory=dict)
    timestamp: Optional[str] = None


class ErrorResponse(BaseModel):
    """Standard error response."""

    success: bool = False
    error: ErrorDetail


class PaginationMeta(BaseModel):
    """Pagination metadata."""

    page: int = 1
    page_size: int = 25
    total: int = 0
    total_pages: int = 0


class PaginatedResponse(BaseModel, Generic[T]):
    """Paginated list response."""

    success: bool = True
    data: list[T] = Field(default_factory=list)
    meta: PaginationMeta


class MessageResponse(BaseModel):
    """Simple message response."""

    success: bool = True
    message: str
  
