"""
Nexora Authentication API Endpoints
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from src.api.dependencies import get_current_active_user
from src.core.database import get_db
from src.models.user import User
from src.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    LoginResponse,
    RefreshTokenRequest,
    TokenResponse,
    UserInfo,
)
from src.schemas.common import MessageResponse, SuccessResponse
from src.services.auth_service import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


def user_to_info(user: User) -> UserInfo:
    """Convert User model to UserInfo schema."""
    return UserInfo(
        id=user.id,
        username=user.username,
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
        status=user.status,
        is_superuser=user.is_superuser,
    )


@router.post(
    "/login",
    response_model=SuccessResponse[LoginResponse],
    status_code=status.HTTP_200_OK,
    summary="User login",
)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate user and return access tokens."""
    user = auth_service.authenticate(db, payload.email, payload.password)
    tokens = auth_service.create_tokens(user)

    return SuccessResponse(
        data=LoginResponse(
            **tokens,
            user=user_to_info(user),
        )
    )


@router.post(
    "/refresh",
    response_model=SuccessResponse[TokenResponse],
    summary="Refresh access token",
)
def refresh_token(payload: RefreshTokenRequest, db: Session = Depends(get_db)):
    """Generate new tokens using refresh token."""
    tokens = auth_service.refresh_tokens(db, payload.refresh_token)
    return SuccessResponse(data=TokenResponse(**tokens))


@router.get(
    "/me",
    response_model=SuccessResponse[UserInfo],
    summary="Get current user",
)
def get_me(current_user: User = Depends(get_current_active_user)):
    """Get current authenticated user's information."""
    return SuccessResponse(data=user_to_info(current_user))


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Logout",
)
def logout(current_user: User = Depends(get_current_active_user)):
    """
    Logout current user.
    Note: For JWT, actual invalidation is client-side.
    Server-side revocation can be added with token blocklist.
    """
    return MessageResponse(message="Logged out successfully")


@router.post(
    "/change-password",
    response_model=MessageResponse,
    summary="Change password",
)
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Change current user's password."""
    auth_service.change_password(
        db,
        current_user,
        payload.current_password,
        payload.new_password,
    )
    return MessageResponse(message="Password changed successfully")
  
