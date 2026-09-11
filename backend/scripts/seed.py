"""
Nexora Database Seed Script
Creates initial organization, superuser, permissions, and roles.
Run: python -m scripts.seed
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy.orm import Session

from src.core.database import SessionLocal
from src.core.security import hash_password
from src.models.organization import Organization, Branch, Department
from src.models.user import User, Role, Permission, UserRole, RolePermission


# Default permissions catalogue
DEFAULT_PERMISSIONS = [
    # Organization
    ("organizations.read", "View Organization", "organization"),
    ("organizations.update", "Update Organization", "organization"),
    ("branches.read", "View Branches", "organization"),
    ("branches.manage", "Manage Branches", "organization"),
    ("departments.read", "View Departments", "organization"),
    ("departments.manage", "Manage Departments", "organization"),
    ("settings.read", "View Settings", "organization"),
    ("settings.manage", "Manage Settings", "organization"),
    # Users
    ("users.read", "View Users", "users"),
    ("users.create", "Create Users", "users"),
    ("users.update", "Update Users", "users"),
    ("users.delete", "Deactivate Users", "users"),
    # Roles
    ("roles.read", "View Roles", "roles"),
    ("roles.create", "Create Roles", "roles"),
    ("roles.update", "Update Roles", "roles"),
    ("roles.delete", "Delete Roles", "roles"),
    # Permissions
    ("permissions.read", "View Permissions", "permissions"),
    # Products
    ("products.read", "View Products", "products"),
    ("products.create", "Create Products", "products"),
    ("products.update", "Update Products", "products"),
    ("products.delete", "Deactivate Products", "products"),
    ("product_categories.read", "View Categories", "products"),
    ("product_categories.manage", "Manage Categories", "products"),
    ("units.read", "View Units", "products"),
    ("units.manage", "Manage Units", "products"),
    ("formulas.read", "View Formulas", "products"),
    ("formulas.create", "Create Formulas", "products"),
    ("formulas.update", "Update Formulas", "products"),
    ("formulas.approve", "Approve Formulas", "products"),
    # Inventory
    ("warehouses.read", "View Warehouses", "inventory"),
    ("warehouses.manage", "Manage Warehouses", "inventory"),
    ("inventory.read", "View Stock", "inventory"),
    ("inventory.movements.read", "View Movements", "inventory"),
    ("inventory.receive", "Receive Stock", "inventory"),
    ("inventory.adjust", "Adjust Stock", "inventory"),
    ("inventory.transfer", "Transfer Stock", "inventory"),
    ("inventory.reports.read", "View Inventory Reports", "inventory"),
    # Production
    ("production.read", "View Production", "production"),
    ("production.create", "Create Production Order", "production"),
    ("production.update", "Update Draft Production", "production"),
    ("production.approve", "Approve Production", "production"),
    ("production.start", "Start Production", "production"),
    ("production.consume", "Consume Materials", "production"),
    ("production.complete", "Complete Production", "production"),
    ("production.cancel", "Cancel Production", "production"),
    # Sales
    ("customers.read", "View Customers", "sales"),
    ("customers.create", "Create Customers", "sales"),
    ("customers.update", "Update Customers", "sales"),
    ("customers.delete", "Deactivate Customers", "sales"),
    ("sales.read", "View Sales", "sales"),
    ("sales.create", "Create Sales Order", "sales"),
    ("sales.update", "Update Sales Order", "sales"),
    ("sales.confirm", "Confirm Sales", "sales"),
    ("sales.complete", "Complete Sales", "sales"),
    ("sales.cancel", "Cancel Sales", "sales"),
]


DEFAULT_ROLES = [
    {
        "name": "Administrator",
        "description": "Full system administrator",
        "permissions": [p[0] for p in DEFAULT_PERMISSIONS],
    },
    {
        "name": "Manager",
        "description": "Department manager",
        "permissions": [
            "products.read", "product_categories.read", "units.read",
            "formulas.read", "warehouses.read", "inventory.read",
            "inventory.movements.read", "inventory.reports.read",
            "production.read", "production.approve", "production.start",
            "production.complete", "sales.read", "sales.confirm",
            "sales.complete", "customers.read", "users.read",
        ],
    },
    {
        "name": "Operator",
        "description": "Operational user",
        "permissions": [
            "products.read", "inventory.read", "production.read",
            "production.start", "production.consume", "sales.read",
            "customers.read",
        ],
    },
    {
        "name": "Viewer",
        "description": "Read-only user",
        "permissions": [
            "products.read", "inventory.read", "production.read",
            "sales.read", "customers.read",
        ],
    },
]


def seed_permissions(db: Session) -> dict:
    """Create default permissions and return a map of code -> Permission."""
    permission_map = {}
    for code, name, module in DEFAULT_PERMISSIONS:
        perm = db.query(Permission).filter(Permission.code == code).first()
        if not perm:
            perm = Permission(
                code=code,
                name=name,
                module=module,
                description=f"Permission to {name.lower()}",
            )
            db.add(perm)
            db.flush()
            print(f"  [+] Permission: {code}")
        permission_map[code] = perm
    db.commit()
    return permission_map


def seed_organization(db: Session) -> Organization:
    """Create default organization if not exists."""
    org = db.query(Organization).filter(Organization.code == "NEXORA-DEFAULT").first()
    if org:
        print(f"  [=] Organization exists: {org.name}")
        return org

    org = Organization(
        name="Default Organization",
        legal_name="Default Organization",
        code="NEXORA-DEFAULT",
        email="admin@nexora.local",
        country="Ethiopia",
        timezone="Africa/Addis_Ababa",
        currency="ETB",
        status="active",
    )
    db.add(org)
    db.commit()
    db.refresh(org)
    print(f"  [+] Organization created: {org.name}")

    # Create default branch
    branch = Branch(
        organization_id=org.id,
        name="Main Branch",
        code="BR-MAIN",
        status="active",
    )
    db.add(branch)
    db.commit()
    print(f"  [+] Branch created: {branch.name}")

    # Create default department
    dept = Department(
        organization_id=org.id,
        branch_id=branch.id,
        name="Administration",
        code="DEP-ADMIN",
        status="active",
    )
    db.add(dept)
    db.commit()
    print(f"  [+] Department created: {dept.name}")

    return org


def seed_superuser(db: Session, org: Organization) -> User:
    """Create default superuser if not exists."""
    user = db.query(User).filter(User.email == "admin@nexora.local").first()
    if user:
        print(f"  [=] Superuser exists: {user.email}")
        return user

    user = User(
        organization_id=org.id,
        username="admin",
        email="admin@nexora.local",
        password_hash=hash_password("Admin@123"),
        first_name="System",
        last_name="Administrator",
        status="active",
        is_superuser=True,
        email_verified=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    print(f"  [+] Superuser created: {user.email} / password: Admin@123")
    return user


def seed_roles(db: Session, org: Organization, permission_map: dict) -> None:
    """Create default roles and assign permissions."""
    for role_def in DEFAULT_ROLES:
        role = (
            db.query(Role)
            .filter(Role.organization_id == org.id, Role.name == role_def["name"])
            .first()
        )
        if not role:
            role = Role(
                organization_id=org.id,
                name=role_def["name"],
                description=role_def["description"],
                is_system=True,
                status="active",
            )
            db.add(role)
            db.flush()
            print(f"  [+] Role: {role.name}")

            # Assign permissions
            for perm_code in role_def["permissions"]:
                perm = permission_map.get(perm_code)
                if perm:
                    rp = RolePermission(role_id=role.id, permission_id=perm.id)
                    db.add(rp)
        else:
            print(f"  [=] Role exists: {role.name}")

    db.commit()


def assign_admin_role(db: Session, user: User, org: Organization) -> None:
    """Assign Administrator role to superuser."""
    admin_role = (
        db.query(Role)
        .filter(Role.organization_id == org.id, Role.name == "Administrator")
        .first()
    )
    if not admin_role:
        return

    existing = (
        db.query(UserRole)
        .filter(UserRole.user_id == user.id, UserRole.role_id == admin_role.id)
        .first()
    )
    if not existing:
        db.add(UserRole(user_id=user.id, role_id=admin_role.id))
        db.commit()
        print(f"  [+] Assigned Administrator role to {user.email}")


def main() -> None:
    """Run seed process."""
    print("=" * 50)
    print("Nexora Database Seeding")
    print("=" * 50)

    db = SessionLocal()
    try:
        print("\n[1/5] Seeding permissions...")
        permission_map = seed_permissions(db)

        print("\n[2/5] Seeding organization...")
        org = seed_organization(db)

        print("\n[3/5] Seeding superuser...")
        user = seed_superuser(db, org)

        print("\n[4/5] Seeding roles...")
        seed_roles(db, org, permission_map)

        print("\n[5/5] Assigning admin role...")
        assign_admin_role(db, user, org)

        print("\n" + "=" * 50)
        print("✅ Seeding completed successfully!")
        print("=" * 50)
        print("\nLogin credentials:")
        print("  Email:    admin@nexora.local")
        print("  Password: Admin@123")
        print("\n⚠️  Change the password after first login!")
        print("=" * 50)

    except Exception as e:
        db.rollback()
        print(f"\n❌ Seeding failed: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
  
