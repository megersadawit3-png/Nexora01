"""
Nexora Organization Service
Business logic for organizations, branches, and departments.
"""

from typing import Optional

from sqlalchemy.orm import Session

from src.core.exceptions import (
    DuplicateError,
    NotFoundError,
    ValidationError,
)
from src.models.organization import Branch, Department, Organization


class OrganizationService:
    """Organization management business logic."""

    # ==========================================
    # Organization
    # ==========================================

    @staticmethod
    def get_organization(db: Session, organization_id: str) -> Organization:
        """Get organization by ID."""
        org = (
            db.query(Organization)
            .filter(Organization.id == organization_id)
            .first()
        )
        if not org:
            raise NotFoundError("Organization")
        return org

    @staticmethod
    def update_organization(
        db: Session, organization_id: str, **updates
    ) -> Organization:
        """Update organization fields."""
        org = OrganizationService.get_organization(db, organization_id)

        allowed_fields = {
            "name",
            "legal_name",
            "email",
            "phone",
            "address",
            "country",
            "timezone",
            "currency",
        }
        for field, value in updates.items():
            if field in allowed_fields and value is not None:
                setattr(org, field, value)

        db.commit()
        db.refresh(org)
        return org

    # ==========================================
    # Branch
    # ==========================================

    @staticmethod
    def list_branches(
        db: Session,
        organization_id: str,
        search: Optional[str] = None,
        status: Optional[str] = None,
    ) -> list[Branch]:
        """List branches in organization."""
        query = db.query(Branch).filter(
            Branch.organization_id == organization_id
        )
        if search:
            query = query.filter(Branch.name.ilike(f"%{search}%"))
        if status:
            query = query.filter(Branch.status == status)
        return query.order_by(Branch.name.asc()).all()

    @staticmethod
    def get_branch(
        db: Session, branch_id: str, organization_id: str
    ) -> Branch:
        """Get branch by ID."""
        branch = (
            db.query(Branch)
            .filter(
                Branch.id == branch_id,
                Branch.organization_id == organization_id,
            )
            .first()
        )
        if not branch:
            raise NotFoundError("Branch")
        return branch

    @staticmethod
    def create_branch(
        db: Session,
        organization_id: str,
        name: str,
        code: str,
        address: Optional[str] = None,
        phone: Optional[str] = None,
    ) -> Branch:
        """Create a new branch."""
        # Check duplicate code within organization
        existing = (
            db.query(Branch)
            .filter(
                Branch.organization_id == organization_id,
                Branch.code == code,
            )
            .first()
        )
        if existing:
            raise DuplicateError("branch code")

        branch = Branch(
            organization_id=organization_id,
            name=name,
            code=code,
            address=address,
            phone=phone,
            status="active",
        )
        db.add(branch)
        db.commit()
        db.refresh(branch)
        return branch

    @staticmethod
    def update_branch(
        db: Session, branch: Branch, **updates
    ) -> Branch:
        """Update branch fields."""
        allowed_fields = {"name", "address", "phone", "status"}
        for field, value in updates.items():
            if field in allowed_fields and value is not None:
                setattr(branch, field, value)

        db.commit()
        db.refresh(branch)
        return branch

    @staticmethod
    def deactivate_branch(db: Session, branch: Branch) -> Branch:
        """Deactivate branch (soft delete)."""
        branch.status = "inactive"
        db.commit()
        db.refresh(branch)
        return branch

    # ==========================================
    # Department
    # ==========================================

    @staticmethod
    def list_departments(
        db: Session,
        organization_id: str,
        branch_id: Optional[str] = None,
        search: Optional[str] = None,
        status: Optional[str] = None,
    ) -> list[Department]:
        """List departments in organization."""
        query = db.query(Department).filter(
            Department.organization_id == organization_id
        )
        if branch_id:
            query = query.filter(Department.branch_id == branch_id)
        if search:
            query = query.filter(Department.name.ilike(f"%{search}%"))
        if status:
            query = query.filter(Department.status == status)
        return query.order_by(Department.name.asc()).all()

    @staticmethod
    def get_department(
        db: Session, department_id: str, organization_id: str
    ) -> Department:
        """Get department by ID."""
        dept = (
            db.query(Department)
            .filter(
                Department.id == department_id,
                Department.organization_id == organization_id,
            )
            .first()
        )
        if not dept:
            raise NotFoundError("Department")
        return dept

    @staticmethod
    def create_department(
        db: Session,
        organization_id: str,
        name: str,
        code: str,
        description: Optional[str] = None,
        branch_id: Optional[str] = None,
        parent_department_id: Optional[str] = None,
    ) -> Department:
        """Create a new department."""
        # Check duplicate code within organization
        existing = (
            db.query(Department)
            .filter(
                Department.organization_id == organization_id,
                Department.code == code,
            )
            .first()
        )
        if existing:
            raise DuplicateError("department code")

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

        # Validate parent department
        if parent_department_id:
            parent = (
                db.query(Department)
                .filter(
                    Department.id == parent_department_id,
                    Department.organization_id == organization_id,
                )
                .first()
            )
            if not parent:
                raise ValidationError("Invalid parent department")

        dept = Department(
            organization_id=organization_id,
            branch_id=branch_id,
            parent_department_id=parent_department_id,
            name=name,
            code=code,
            description=description,
            status="active",
        )
        db.add(dept)
        db.commit()
        db.refresh(dept)
        return dept

    @staticmethod
    def update_department(
        db: Session,
        dept: Department,
        organization_id: str,
        **updates,
    ) -> Department:
        """Update department fields."""
        # Validate parent if changing
        new_parent_id = updates.get("parent_department_id")
        if new_parent_id and new_parent_id != dept.parent_department_id:
            if new_parent_id == dept.id:
                raise ValidationError("Department cannot be its own parent")
            parent = (
                db.query(Department)
                .filter(
                    Department.id == new_parent_id,
                    Department.organization_id == organization_id,
                )
                .first()
            )
            if not parent:
                raise ValidationError("Invalid parent department")

        allowed_fields = {
            "name",
            "description",
            "branch_id",
            "parent_department_id",
            "status",
        }
        for field, value in updates.items():
            if field in allowed_fields and value is not None:
                setattr(dept, field, value)

        db.commit()
        db.refresh(dept)
        return dept

    @staticmethod
    def deactivate_department(db: Session, dept: Department) -> Department:
        """Deactivate department (soft delete)."""
        dept.status = "inactive"
        db.commit()
        db.refresh(dept)
        return dept


organization_service = OrganizationService()
