# ==========================================
# Nexora Makefile
# Common development commands
# ==========================================

.PHONY: help up down restart logs build rebuild clean \
        backend-shell frontend-shell db-shell \
        migrate seed test test-backend test-frontend \
        install-backend install-frontend

# ==========================================
# Default
# ==========================================
help:
	@echo "Nexora Development Commands"
	@echo "================================"
	@echo ""
	@echo "Docker:"
	@echo "  make up              Start all services"
	@echo "  make down            Stop all services"
	@echo "  make restart         Restart all services"
	@echo "  make logs            Follow logs"
	@echo "  make build           Build all images"
	@echo "  make rebuild         Rebuild and restart"
	@echo "  make clean           Remove containers and volumes"
	@echo ""
	@echo "Database:"
	@echo "  make migrate         Run database migrations"
	@echo "  make seed            Seed initial data"
	@echo "  make db-shell        Open PostgreSQL shell"
	@echo ""
	@echo "Shells:"
	@echo "  make backend-shell   Open backend container shell"
	@echo "  make frontend-shell  Open frontend container shell"
	@echo ""
	@echo "Tests:"
	@echo "  make test            Run all tests"
	@echo "  make test-backend    Run backend tests"
	@echo "  make test-frontend   Run frontend tests"
	@echo ""
	@echo "Local install (without Docker):"
	@echo "  make install-backend  Install backend dependencies"
	@echo "  make install-frontend Install frontend dependencies"

# ==========================================
# Docker
# ==========================================
up:
	docker-compose up -d
	@echo "Nexora is starting..."
	@echo "Frontend: http://localhost:3000"
	@echo "Backend:  http://localhost:8000"
	@echo "API Docs: http://localhost:8000/docs"

down:
	docker-compose down

restart:
	docker-compose restart

logs:
	docker-compose logs -f

logs-backend:
	docker-compose logs -f backend

logs-frontend:
	docker-compose logs -f frontend

build:
	docker-compose build

rebuild:
	docker-compose down
	docker-compose build --no-cache
	docker-compose up -d

clean:
	docker-compose down -v
	@echo "Containers and volumes removed."

# ==========================================
# Shells
# ==========================================
backend-shell:
	docker-compose exec backend /bin/bash

frontend-shell:
	docker-compose exec frontend /bin/sh

db-shell:
	docker-compose exec postgres psql -U nexora -d nexora

# ==========================================
# Database
# ==========================================
migrate:
	docker-compose exec backend alembic upgrade head

migrate-create:
	@read -p "Migration name: " name; \
	docker-compose exec backend alembic revision --autogenerate -m "$$name"

seed:
	docker-compose exec backend python -m scripts.seed

# ==========================================
# Local Install
# ==========================================
install-backend:
	cd backend && python -m venv venv && \
	. venv/bin/activate && \
	pip install -r requirements.txt
	@echo "Backend installed. Activate with: cd backend && source venv/bin/activate"

install-frontend:
	cd frontend && npm install
	@echo "Frontend installed."

# ==========================================
# Tests
# ==========================================
test: test-backend test-frontend

test-backend:
	docker-compose exec backend pytest -v

test-frontend:
	cd frontend && npm test

# ==========================================
# Development Helpers
# ==========================================
dev-backend:
	cd backend && uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

dev-frontend:
	cd frontend && npm run dev

dev-migrate:
	cd backend && alembic upgrade head

dev-seed:
	cd backend && python -m scripts.seed

# ==========================================
# Info
# ==========================================
status:
	@docker-compose ps

health:
	@curl -s http://localhost:8000/health | head -c 200
	@echo ""
