# Nexora Documentation

This directory contains the complete specification and design documentation for the Nexora Enterprise Operating Platform.

## Document Overview

| Document | Purpose |
|----------|---------|
| MasterBlueprint.md | Vision, principles, and system constitution |
| SRS.md | Software Requirements Specification |
| SDD.md | System Design Document |
| TSD.md | Technical Specification Document |
| SAD.md | System Architecture Document |
| API.md | API Specification |
| DDD.md | Database Design Document |

## Reading Order

For new team members, read the documents in this order:

1. Master Blueprint - Understand the vision and principles
2. SRS - Understand what the system must do
3. SDD - Understand how the system is designed
4. SAD - Understand the overall architecture
5. TSD - Understand the technical implementation
6. API - Understand the API contract
7. DDD - Understand the database design

## Core Principles

1. Customer Ownership - Customer owns data, system, and configuration
2. Self-Hosted - Each organization runs its own installation
3. Single-Tenant - One installation = one organization
4. Zero Hidden Access - All capabilities documented and authorized
5. Modular - Enable only needed modules
6. API-First - All capabilities accessible through APIs
7. Multi-Language - English, Amharic, Afaan Oromoo
8. Data Export Freedom - Organizations can export data anytime

## Architecture Summary

User (Web / Desktop / Mobile)
              |
         API Gateway
              |
     +--------+--------+
     |        |        |
 Identity  Business   AI
 Service   Modules   Service
     +--------+--------+
              |
      Data Layer (PostgreSQL)
              |
       Infrastructure Layer

## Core Modules

### Platform (Core)
- Identity & Access Management
- Organization Management
- User Management
- Roles & Permissions
- Workflow Engine
- Notifications
- Document Management
- Audit & Logging
- Configuration Management

### Business
- Products & Formulas
- Inventory & Warehouse
- Production
- Purchasing
- Sales
- Quality
- Maintenance
- Finance
- Human Resources

### Intelligence
- AI Assistant
- Predictive Analytics
- Recommendations
- Business Insights

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.11+ / FastAPI |
| Frontend | React 18+ / TypeScript |
| Mobile | Flutter |
| Database | PostgreSQL 15+ |
| Cache | Redis 7+ |
| ORM | SQLAlchemy 2.0 |
| Migrations | Alembic |
| Containers | Docker |

## Document Status

| Document | Status |
|----------|--------|
| Master Blueprint | Complete |
| SRS | Complete |
| SDD | Complete |
| TSD | Complete |
| SAD | Complete |
| API Spec | Complete |
| DDD | Complete |
