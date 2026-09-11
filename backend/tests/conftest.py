"""
Pytest fixtures for Nexora backend tests.
"""

import os
from typing import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

# Set test environment variables BEFORE importing app
os.environ["APP_ENV"] = "test"
os.environ["DEBUG"] = "false"
os.environ["SECRET_KEY"] = "test-secret-key"
os.environ["DATABASE_URL"] = os.environ.get(
    "DATABASE_URL",
    "postgresql://nexora:nexora@localhost:5432/nexora_test",
)

from src.core.database import Base, get_db  # noqa: E402
from src.main import app  # noqa: E402
from src.models import *  # noqa: E402,F401,F403


TEST_DATABASE_URL = os.environ["DATABASE_URL"]

engine = create_engine(TEST_DATABASE_URL, pool_pre_ping=True)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session", autouse=True)
def setup_database() -> Generator[None, None, None]:
    """Create all tables once per test session."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def db() -> Generator[Session, None, None]:
    """Provide a database session with rollback after each test."""
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)

    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture()
def client(db: Session) -> Generator[TestClient, None, None]:
    """Provide a FastAPI test client with overridden DB dependency."""

    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def sample_organization(db: Session):
    """Create a sample organization."""
    from src.models.organization import Branch, Department, Organization

    org = Organization(
        name="Test Organization",
        code="TEST-ORG",
        email="test@example.com",
        status="active",
    )
    db.add(org)
    db.flush()

    branch = Branch(
        organization_id=org.id,
        name="Main Branch",
        code="BR-001",
        status="active",
    )
    db.add(branch)
    db.flush()

    dept = Department(
        organization_id=org.id,
        branch_id=branch.id,
        name="Test Department",
        code="DEP-001",
        status="active",
    )
    db.add(dept)
    db.commit()
    db.refresh(org)
    return org


@pytest.fixture()
def sample_user(db: Session, sample_organization):
    """Create a sample superuser."""
    from src.core.security import hash_password
    from src.models.user import User

    user = User(
        organization_id=sample_organization.id,
        username="testuser",
        email="testuser@example.com",
        password_hash=hash_password("Test@1234"),
        first_name="Test",
        last_name="User",
        status="active",
        is_superuser=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture()
def auth_headers(client: TestClient, sample_user) -> dict:
    """Provide authentication headers for a superuser."""
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": sample_user.email,
            "password": "Test@1234",
        },
    )
    assert response.status_code == 200, response.text
    token = response.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}
  
