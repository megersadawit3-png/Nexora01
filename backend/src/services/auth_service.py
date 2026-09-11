"""
Nexora Authentication Service
Handles login, token refresh, password management.
"""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from src.core.config import settings
from src.core.exceptions import (
    InvalidCredentialsError,
    NotFoundError,
    TokenInvalidError,
    ValidationError,
)
from src.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from src.models.user import User


class AuthService:
    """Authentication business logic."""

    @staticmethod
    def authenticate(db: Session, email: str, password: str) -> User:
        """Authenticate user by email and password."""
        user = db.query(User).filter(User.email == email).first()
        if not user:
            raise InvalidCredentialsError()

        if not verify_password(password, user.password_hash):
            raise InvalidCredentialsError()

        if user.status != "active":
            raise ValidationError("Account is not active")

        # Update last login
        user.last_login_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(user)

        return user

    @staticmethod
    def create_tokens(user: User) -> dict:
        """Create access and refresh tokens for a user."""
        access_token = create_access_token(
            subject=user.id,
            extra_claims={
                "email": user.email,
                "username": user.username,
                "is_superuser": user.is_superuser,
            },
        )
        refresh_token = create_refresh_token(subject=user.id)

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "Bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        }

    @staticmethod
    def refresh_tokens(db: Session, refresh_token: str) -> dict:
        """Generate new tokens from a valid refresh token."""
        payload = decode_token(refresh_token)
        if not payload:
            raise TokenInvalidError()

        if payload.get("type") != "refresh":
            raise TokenInvalidError()

        user_id = payload.get("sub")
        if not user_id:
            raise TokenInvalidError()

        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise TokenInvalidError()

        if user.status != "active":
            raise ValidationError("Account is not active")

        return AuthService.create_tokens(user)

    @staticmethod
    def change_password(
        db: Session, user: User, current_password: str, new_password: str
    ) -> None:
        """Change user password."""
        if not verify_password(current_password, user.password_hash):
            raise InvalidCredentialsError()

        if len(new_password) < 8:
            raise ValidationError("New password must be at least 8 characters")

        if current_password == new_password:
            raise ValidationError("New password must be different from current password")

        user.password_hash = hash_password(new_password)
        db.commit()

    @staticmethod
    def get_user_by_id(db: Session, user_id: str) -> User:
        """Get user by ID."""
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise NotFoundError("User")
        return user


auth_service = AuthService()
