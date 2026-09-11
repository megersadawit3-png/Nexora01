"""
Nexora User Service
Business logic for user management.
"""

from typing import Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session

from src.core.exceptions import (
    DuplicateError,
    NotFoundError,
    ValidationError,
)
from src.core.security import hash_password
from src.models.organization import Branch, Department
from src.models.user import User, Role, UserRole


class UserService:
    """User management business logic."""

    @staticmethod
    def list_users(
        db: Session,
        organization_id: str,
        page: int = 1,
        page_size: int = 25,
        search: Optional[str] = None,
        status: Optional[str] = None,
        branch_id: Optional[str] = None,
        department_id: Optional[str] = None,
    ) -> tuple[list[User], int]:
        """List users with filters and pagination."""
        query = db.query(User).filter(User.organization_id == organization_id)

        if search:
            search_pattern = f"%{search}%"
            query = query.filter(
                or_(
                    User.username.ilike(search_pattern),
                    User.email.ilike(search_pattern),
                    User.first_name.ilike(search_pattern),
                    User.last_name.ilike(search_pattern),
                )
            )

        if status:
            query = query.filter(User.status == status)

        if branch_id:
            query = query.filter(User.branch_id == branch_id)

        if department_id:
            query = query.filter(User.department_id == department_id)

        total = query.count()
        offset = (page - 1) * page_size
        users = (
            query.order_by(User.created_at.desc())
            .offset(offset)
            .limit(page_size)
            .all()
        )

        return users, total

    @staticmethod
    def get_user(db: Session, user_id: str, organization_id: str) -> User:
        """Get a user by ID within an organization."""
        user = (
            db.query(User)
            .filter(User.id == user_id, User.organization_id == organization_id)
            .first()
        )
        if not user:
            raise NotFoundError("User")
        return user

    @staticmethod
    def create_user(
        db: Session,
        organization_id: str,
        username: str,
        email: Optional[str],
        password: str,
        first_name: str,
        last_name: str,
        phone: Optional[str] = None,
        branch_id: Optional[str] = None,
        department_id: Optional[str] = None,
        role_ids: Optional[list[str]] = None,
        is_superuser: bool = False,
    ) -> User:
        """Create a new user."""
        # Check duplicate username
        existing_username = (
            db.query(User).filter(User.username == username).first()
        )
        if existing_username:
            raise DuplicateError("username")

        # Check duplicate email
        if email:
            existing_email = db.query(User).filter(User.email == email).first()
            if existing_email:
                raise DuplicateError("email")

        # Validate branch
        if branch_id:
            branch = (
                db.query(Branch)
                .filter(
                    Branch.id == branch_id,
                    Branch.organization_id == organization_id,
                )
                .first()
            )
            if not branch:
                raise ValidationError("Invalid branch")

        # Validate department
        if department_id:
            dept = (
                db.query(Department)
                .filter(
                    Department.id == department_id,
                    Department.organization_id == organization_id,
                )
                .first()
            )
            if not dept:
                raise ValidationError("Invalid department")

        user = User(
            organization_id=organization_id,
            branch_id=branch_id,
            department_id=department_id,
            username=username,
            email=email,
            phone=phone,
            password_hash=hash_password(password),
            first_name=first_name,
            last_name=last_name,
            status="active",
            is_superuser=is_superuser,
            email_verified=False,
            phone_verified=False,
        )
        db.add(user)
        db.flush()

        # Assign roles
        if role_ids:
            for role_id in role_ids:
                role = (
                    db.query(Role)
                    .filter(
                        Role.id == role_id,
                        Role.organization_id == organization_id,
                    )
                    .first()
                )
                if role:
                    db.add(UserRole(user_id=user.id, role_id=role.id))

        db.commit()
        db.refresh(user)
        return user

    @staticmethod
    def update_user(
        db: Session,
        user: User,
        organization_id: str,
        **updates,
    ) -> User:
        """Update user fields."""
        # Validate email uniqueness if changing
        new_email = updates.get("email")
        if new_email and new_email != user.email:
            existing = (
                db.query(User)
                .filter(User.email == new_email, User.id != user.id)
                .first()
            )
            if existing:
                raise DuplicateError("email")

        # Validate branch
        new_branch_id = updates.get("branch_id")
        if new_branch_id and new_branch_id != user.branch_id:
            branch = (
                db.query(Branch)
                .filter(
                    Branch.id == new_branch_id,
                    Branch.organization_id == organization_id,
                )
                .first()
            )
            if not branch:
                raise ValidationError("Invalid branch")

        # Validate department
        new_dept_id = updates.get("department_id")
        if new_dept_id and new_dept_id != user.department_id:
            dept = (
                db.query(Department)
                .filter(
                    Department.id == new_dept_id,
                    Department.organization_id == organization_id,
                )
                .first()
            )
            if not dept:
                raise ValidationError("Invalid department")

        # Apply updates
        allowed_fields = {
            "email",
            "phone",
            "first_name",
            "last_name",
            "branch_id",
            "department_id",
            "status",
        }
        for field, value in updates.items():
            if field in allowed_fields and value is not None:
                setattr(user, field, value)

        db.commit()
        db.refresh(user)
        return user

    @staticmethod
    def deactivate_user(db: Session, user: User, current_user: User) -> User:
        """Deactivate a user (soft delete)."""
        if user.id == current_user.id:
            raise ValidationError("Cannot deactivate your own account")

        if user.is_superuser and not current_user.is_superuser:
            raise ValidationError("Cannot deactivate a superuser")

        user.status = "inactive"
        db.commit()
        db.refresh(user)
        return user

    @staticmethod
    def get_user_roles(db: Session, user: User) -> list[str]:
        """Get role names for a user."""
        roles = (
            db.query(Role.name)
            .join(UserRole, UserRole.role_id == Role.id)
            .filter(UserRole.user_id == user.id)
            .all()
        )
        return [r[0] for r in roles]


user_service = UserService()
