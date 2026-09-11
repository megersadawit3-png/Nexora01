"""
Nexora API v1 Router
Aggregates all v1 endpoint routers.
"""

from fastapi import APIRouter

from src.api.v1 import (
    auth,
    inventory,
    organizations,
    production,
    products,
    roles,
    sales,
    users,
)

api_router = APIRouter(prefix="/api/v1")

# Authentication & Identity
api_router.include_router(auth.router)

# User Management
api_router.include_router(users.router)

# Roles & Permissions
api_router.include_router(roles.router)

# Organization, Branches, Departments
api_router.include_router(organizations.router)

# Products, Categories, Units, Formulas
api_router.include_router(products.router)

# Inventory: Warehouses, Stock, Movements
api_router.include_router(inventory.router)

# Production Orders
api_router.include_router(production.router)

# Sales: Customers, Sales Orders
api_router.include_router(sales.router)
