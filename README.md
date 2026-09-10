# Nexora Enterprise Operating Platform

Nexora is a modular, self-hosted enterprise operating platform that helps organizations manage their complete operations — production, inventory, sales, purchasing, quality, finance, HR, and more — through one unified system.

## Core Philosophy

- Customer Owns Everything — Data, system, and configuration belong entirely to the customer organization.
- Self-Hosted — Each organization runs its own installation on its own server and domain.
- Single-Tenant — One installation = one organization.
- Zero Hidden Access — Every capability is documented and authorized.
- Modular — Enable only the modules the organization needs.
- API-First — Every capability is accessible through secure APIs.
- Multi-Language — English, Amharic, Afaan Oromoo.
- Data Export Freedom — Organizations can export their data at any time.

## Architecture

User (Web / Desktop / Mobile)
-> API Gateway
-> Identity / Business / AI Services
-> Data Layer (PostgreSQL)
-> Infrastructure

## Technology Stack

- Backend: Python + FastAPI
- Frontend: React + TypeScript
- Mobile: Flutter
- Database: PostgreSQL
- Cache: Redis
- ORM: SQLAlchemy + Alembic
- Container: Docker

## Project Structure

Nexora01/
- backend/    (Python + FastAPI)
- frontend/   (React + TypeScript)
- mobile/     (Flutter)
- docs/       (Documentation)
- docker-compose.yml
- README.md

## License

MIT License — see LICENSE file.
