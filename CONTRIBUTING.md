# Contributing to Nexora

Thank you for your interest in contributing to Nexora Enterprise Operating Platform.

## Getting Started

1. Fork the repository
2. Clone your fork
3. Create a feature branch
4. Make your changes
5. Run tests
6. Submit a pull request

## Development Setup

### Prerequisites

- Docker & Docker Compose
- Git

### Quick Start

git clone https://github.com/yourusername/Nexora01.git
cd Nexora01
make up
make migrate
make seed

Access:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

### Default Credentials

Email:    admin@nexora.local
Password: Admin@123

Change the password immediately after first login.

## Development Workflow

### Branch Naming

- feature/description - New features
- fix/description - Bug fixes
- docs/description - Documentation
- refactor/description - Code refactoring
- test/description - Test additions

### Commit Messages

Format: type: short description

Types: feat, fix, docs, style, refactor, test, chore

Examples:
- feat: add product formula versioning
- fix: correct stock deduction on sales completion
- docs: update API specification

## Code Standards

### Backend (Python)

- Follow PEP 8
- Use type hints
- Maximum line length: 100
- Write docstrings for public functions
- Use ruff for linting
- Use mypy for type checking

### Frontend (TypeScript/React)

- Use TypeScript strict mode
- Functional components with hooks
- Meaningful component names
- Keep components focused and small
- Use the existing service layer for API calls

### Database

- All schema changes must go through Alembic migrations
- Never modify production schema manually
- Test migrations on realistic data before deployment

## Testing

Backend:  make test-backend
Frontend: make test-frontend
All:      make test

## Pull Request Process

1. Update documentation if needed
2. Add tests for new functionality
3. Ensure all tests pass
4. Update the CHANGELOG if applicable
5. Request review from maintainers

## Code Review Guidelines

Reviewers should verify:

- Code follows project standards
- Tests are included and pass
- Documentation is updated
- Security implications are considered
- Performance impact is acceptable
- No breaking changes without migration path

## Architecture Principles

All contributions must respect Nexora's foundational principles:

1. Customer Ownership - Customer owns their data and system
2. Security by Design - Security considered from the beginning
3. Modular Architecture - Independent, loosely-coupled modules
4. API-First - All capabilities exposed through APIs
5. Configuration Before Customization - Configurable over hardcoded
6. Single Source of Truth - No duplicate business data
7. Complete Traceability - Every critical action is auditable
8. Least Privilege - Users get only needed permissions

See docs/MasterBlueprint.md for the complete system constitution.

## Reporting Issues

When reporting issues, include:

- Clear description of the problem
- Steps to reproduce
- Expected vs actual behavior
- Environment details (OS, browser, version)
- Relevant logs or screenshots

## Security

Do not report security vulnerabilities through public issues.

Report security issues privately to the maintainers.

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

## Questions?

Open a discussion or contact the maintainers.
