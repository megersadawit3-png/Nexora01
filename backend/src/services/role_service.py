"""
Nexora Role Service
Business logic for roles and permissions.
"""

from typing import Optional

from sqlalchemy.orm import Session

from src.core.exceptions import (
    DuplicateError,
    NotFoundError,
    ValidationError,
)
from src.models.user import Permission, Role, RolePermission, UserRole


class RoleService:
    """Role management business logic."""

    @staticmethod
    def list_roles(
        db: Session,
        organization_id: str,
        page: int = 1,
        page_size: int = 25,
        search: Optional[str] = None,
        status: Optional[str] = None,
    ) -> tuple[list[Role], int]:
        """List roles with filters and pagination."""
        query = db.query(Role).filter(Role.organization_id == organization_id)

        if search:
            query = query.filter(Role.name.ilike(f"%{search}%"))

        if status:
            query = query.filter(Role.status == status)

        total = query.count()
        offset = (page - 1) * page_size
        roles = (
            query.order_by(Role.name.asc())
            .offset(offset)
            .limit(page_size)
            .all()
        )

        return roles, total

    @staticmethod
    def get_role(db: Session, role_id: str, organization_id: str) -> Role:
        """Get a role by ID within an organization."""
        role = (
            db.query(Role)
            .filter(Role.id == role_id, Role.organization_id == organization_id)
            .first()
        )
        if not role:
            raise NotFoundError("Role")
        return role

    @staticmethod
    def create_role(
        db: Session,
        organization_id: str,
        name: str,
        description: Optional[str] = None,
        permission_ids: Optional[list[str]] = None,
    ) -> Role:
        """Create a new role."""
        # Check duplicate name
        existing = (
            db.query(Role)
            .filter(
                Role.organization_id == organization_id,
                Role.name == name,
            )
            .first()
        )
        if existing:
            raise DuplicateError("role name")

        role = Role(
            organization_id=organization_id,
            name=name,
            description=description,
            is_system=False,
            status="active",
        )
        db.add(role)
        db.flush()

        # Assign permissions
        if permission_ids:
            RoleService._assign_permissions(db, role, permission_ids)

        db.commit()
        db.refresh(role)
        return role

    @staticmethod
    def update_role(
        db: Session,
        role: Role,
        organization_id: str,
        **updates,
    ) -> Role:
        """Update role fields."""
        if role.is_system:
            raise ValidationError("Cannot modify system roles")

        # Check duplicate name
        new_name = updates.get("name")
        if new_name and new_name != role.name:
            existing = (
                db.query(Role)
                .filter(
                    Role.organization_id == organization_id,
                    Role.name == new_name,
                    Role.id != role.id,
                )
                .first()
            )
            if existing:
                raise DuplicateError("role name")

        allowed_fields = {"name", "description", "status"}
        for field, value in updates.items():
            if field in allowed_fields and value is not None:
                setattr(role, field, value)

        db.commit()
        db.refresh(role)
        return role

    @staticmethod
    def delete_role(db: Session, role: Role) -> None:
        """Delete a role (only if not system)."""
        if role.is_system:
            raise ValidationError("Cannot delete system roles")

        # Check if role is assigned to any user
        assigned_count = (
            db.query(UserRole).filter(UserRole.role_id == role.id).count()
        )
        if assigned_count > 0:
            raise ValidationError(
                f"Cannot delete role: assigned to {assigned_count} user(s)"
            )

        db.delete(role)
        db.commit()

    @staticmethod
    def _assign_permissions(
        db: Session, role: Role, permission_ids: list[str]
    ) -> None:
        """Assign permissions to a role (replaces existing)."""
        # Remove existing
        db.query(RolePermission).filter(
            RolePermission.role_id == role.id
        ).delete()

        # Add new
        for perm_id in permission_ids:
            perm = db.query(Permission).filter(Permission.id == perm_id).first()
            if perm:
                db.add(RolePermission(role_id=role.id, permission_id=perm.id))

    @staticmethod
    def assign_permissions(
        db: Session,
        role: Role,
        permission_ids: list[str],
    ) -> Role:
        """Assign permissions to a role."""
        if role.is_system:
            raise ValidationError("Cannot modify system role permissions")

        RoleService._assign_permissions(db, role, permission_ids)
        db.commit()
        db.refresh(role)
        return role

    @staticmethod
    def get_role_permissions(db: Session, role: Role) -> list[Permission]:
        """Get all permissions for a role."""
        return (
            db.query(Permission)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .filter(RolePermission.role_id == role.id)
            .all()
        )

    @staticmethod
    def list_all_permissions(db: Session) -> list[Permission]:
        """List all permissions in the system."""
        return db.query(Permission).order_by(Permission.module, Permission.code).all()


role_service = RoleService()
