# Changelog

All notable changes to Nexora Enterprise Operating Platform will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Planned
- Purchasing module
- Quality management module
- Maintenance module
- Finance module
- HR module
- Document management
- AI assistant integration
- Advanced analytics and reporting
- Mobile application (Flutter)
- Multi-language support (Amharic, Afaan Oromoo)

---

## [0.1.0] - 2026-09-11

### Added

#### Backend
- FastAPI application foundation
- PostgreSQL database integration with SQLAlchemy 2.0
- Alembic migration system
- JWT-based authentication (access + refresh tokens)
- Password hashing with bcrypt
- Standardized exception handling
- Standardized API response format

#### Core Modules
- **Authentication**: login, logout, refresh, change password
- **Users**: create, list, update, deactivate with RBAC
- **Roles & Permissions**: role CRUD, permission assignment
- **Organization**: organization, branches, departments
- **Products**: products, categories, units, formulas
- **Inventory**: warehouses, stock balances, stock movements, receipts, adjustments, transfers
- **Production**: production orders, material consumption, completion with GRN
- **Sales**: customers, sales orders, order confirmation, completion

#### Frontend
- React 18 + TypeScript + Vite
- Tailwind CSS styling
- React Query for data fetching
- React Hook Form with Zod validation
- Auth service with automatic token handling
- Main layout with sidebar navigation
- Pages: Login, Dashboard, Products, Inventory, Production, Sales, Users, Roles, Organization
- 404 page

#### Infrastructure
- Docker Compose setup (backend, frontend, PostgreSQL, Redis)
- Backend Dockerfile with multi-stage build
- Frontend Dockerfile with Nginx
- Nginx configuration with API proxy
- GitHub Actions CI workflow
- Makefile with common dev commands

#### Testing
- Pytest fixtures and test database setup
- Authentication tests
- User management tests
- Roles and permissions tests
- Organization tests
- Product and formula tests
- Inventory tests (receipts, adjustments, transfers)
- Production tests (full lifecycle)
- Sales tests (full lifecycle)

#### Documentation
- Master Blueprint with system principles
- Software Requirements Specification (SRS)
- System Design Document (SDD)
- Technical Specification Document (TSD)
- System Architecture Document (SAD)
- API Specification
- Database Design Document (DDD)
- Contributing guidelines
- README with project overview

#### Database Schema
- Core tables: organizations, branches, departments
- Identity tables: users, roles, permissions, user_roles, role_permissions
- Product tables: products, product_categories, units, product_formulas, formula_items
- Inventory tables: warehouses, stock_balances, stock_movements
- Production tables: production_orders, production_materials
- Sales tables: customers, sales_orders, sales_order_items
- Audit and system tables: audit_logs, system_settings

### Security
- JWT-based authentication
- Role-based access control (RBAC)
- Fine-grained permissions
- Password hashing with bcrypt
- CORS configuration
- Input validation with Pydantic
- SQL injection protection via SQLAlchemy ORM
- Organization-scoped data access

### Technical Details

#### API Standards
- RESTful endpoints under `/api/v1/`
- Standard success response: `{ success: true, data: {...}, meta: {...} }`
- Standard error response: `{ success: false, error: { code, message, details } }`
- HTTP status codes follow RFC 7231
- Idempotency support for critical operations

#### Database Standards
- UUID primary keys
- Soft deletion for critical records
- Transactional integrity for stock operations
- Row-level locking for concurrency control
- Organization isolation on all tenant-owned tables
- Standard timestamps (created_at, updated_at)

#### Business Rules
- Formula versioning (formulas never modified, always new versions)
- Production requires active formula
- Cannot complete production without starting it
- Insufficient stock prevents sales confirmation and material consumption
- Stock cannot go negative (configurable per organization)
- All stock changes create movements (immutable history)

---

## Version History Summary

| Version | Date       | Highlights                              |
|---------|------------|-----------------------------------------|
| 0.1.0   | 2026-09-11 | Initial MVP with core modules           |

---

## Roadmap

### Version 0.2.0 (Next)
- Purchasing and supplier management
- Quality control inspections
- Basic reporting and dashboards

### Version 0.3.0
- Finance and accounting
- Human resources
- Maintenance and assets

### Version 1.0.0 (Stable Release)
- Complete module coverage
- AI assistant integration
- Mobile application
- Multi-language support
- Production-ready deployment guides

---

## Notes

- This project follows [Semantic Versioning](https://semver.org/)
- Major versions may include breaking API changes
- Minor versions add functionality in a backward-compatible manner
- Patch versions include backward-compatible bug fixes
