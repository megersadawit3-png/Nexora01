"""
Nexora Custom Exceptions
Standardized error handling across the application.
"""

from typing import Any, Optional


class NexoraException(Exception):
    """Base exception for all Nexora errors."""

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 400,
        details: Optional[dict[str, Any]] = None,
    ):
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)


# ==========================================
# Authentication Errors
# ==========================================

class AuthenticationError(NexoraException):
    def __init__(self, message: str = "Authentication failed"):
        super().__init__(
            code="AUTHENTICATION_ERROR",
            message=message,
            status_code=401,
        )


class InvalidCredentialsError(NexoraException):
    def __init__(self):
        super().__init__(
            code="INVALID_CREDENTIALS",
            message="Invalid email or password",
            status_code=401,
        )


class TokenExpiredError(NexoraException):
    def __init__(self):
        super().__init__(
            code="TOKEN_EXPIRED",
            message="Authentication token has expired",
            status_code=401,
        )


class TokenInvalidError(NexoraException):
    def __init__(self):
        super().__init__(
            code="TOKEN_INVALID",
            message="Authentication token is invalid",
            status_code=401,
        )


# ==========================================
# Authorization Errors
# ==========================================

class AuthorizationError(NexoraException):
    def __init__(self, message: str = "Permission denied"):
        super().__init__(
            code="AUTHORIZATION_ERROR",
            message=message,
            status_code=403,
        )


class InsufficientPermissionsError(NexoraException):
    def __init__(self, permission: str = ""):
        super().__init__(
            code="INSUFFICIENT_PERMISSIONS",
            message=f"Permission denied: {permission}" if permission else "Permission denied",
            status_code=403,
        )


# ==========================================
# Resource Errors
# ==========================================

class NotFoundError(NexoraException):
    def __init__(self, resource: str = "Resource"):
        super().__init__(
            code=f"{resource.upper()}_NOT_FOUND",
            message=f"{resource} was not found",
            status_code=404,
        )


class ConflictError(NexoraException):
    def __init__(self, message: str = "Resource conflict"):
        super().__init__(
            code="CONFLICT",
            message=message,
            status_code=409,
        )


class DuplicateError(NexoraException):
    def __init__(self, field: str = ""):
        super().__init__(
            code="DUPLICATE_RECORD",
            message=f"Record with this {field} already exists" if field else "Duplicate record",
            status_code=409,
        )


# ==========================================
# Validation Errors
# ==========================================

class ValidationError(NexoraException):
    def __init__(self, message: str = "Validation failed", details: Optional[dict] = None):
        super().__init__(
            code="VALIDATION_ERROR",
            message=message,
            status_code=422,
            details=details,
        )


# ==========================================
# Business Logic Errors
# ==========================================

class BusinessRuleError(NexoraException):
    def __init__(self, code: str, message: str, details: Optional[dict] = None):
        super().__init__(
            code=code,
            message=message,
            status_code=422,
            details=details,
        )


class InsufficientStockError(NexoraException):
    def __init__(self, product: str = "", required: float = 0, available: float = 0):
        super().__init__(
            code="INSUFFICIENT_STOCK",
            message="Insufficient stock for the requested operation",
            status_code=422,
            details={
                "product": product,
                "required": required,
                "available": available,
            },
        )


# ==========================================
# System Errors
# ==========================================

class InternalServerError(NexoraException):
    def __init__(self, message: str = "Internal server error"):
        super().__init__(
            code="INTERNAL_SERVER_ERROR",
            message=message,
            status_code=500,
        )
      
