
import os
os.environ["SENTRY_DSN"] = ""
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database import DATABASE_URL, Base, get_db
from main import app
from models.user import User
from utils.security import hash_password
from utils.token import create_access_token

# Separate test database configuration
test_db_url = make_url(DATABASE_URL)

test_db_host = os.getenv("TEST_DB_HOST", "localhost")

if test_db_host:
    test_db_url = test_db_url.set(host=test_db_host)

TEST_DATABASE_URL = test_db_url.set(
    database="bank_loan_test_db"
)

# Test database engine
test_engine = create_engine(TEST_DATABASE_URL)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine
)


# Override database dependency
def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def override_database():
    app.dependency_overrides[get_db] = override_get_db

    yield

    app.dependency_overrides.pop(get_db, None)


# Create test client
@pytest.fixture
def client():
    return TestClient(app)


# Setup and cleanup test database
@pytest.fixture(autouse=True)
def setup_test_db():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    yield

    Base.metadata.drop_all(bind=test_engine)


# Database session fixture
@pytest.fixture
def db():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


# Create test user
@pytest.fixture
def test_user(db):
    user = User(
        full_name="Test User",
        email="test@example.com",
        phone="9999999999",
        hashed_password=hash_password("Test@123"),
        role="applicant",
        is_active=True
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


# Generate authentication token
@pytest.fixture
def auth_token(test_user):
    return create_access_token({
        "sub": str(test_user.id),
        "role": test_user.role
    })
