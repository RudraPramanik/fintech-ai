from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

# Ensure test DB is used before app imports bind the engine.
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://postgres:postgres@localhost:5432/pin_reset_harness_test",
)
os.environ.setdefault("DEMO_EXPOSE_OTP", "true")
os.environ.setdefault("REQUIRED_CHALLENGES", "3")
os.environ.setdefault("LOCKOUT_THRESHOLD", "3")
os.environ.setdefault("SESSION_TTL_MINUTES", "30")
os.environ.setdefault("LLM_PROVIDER", "fake")

from app.config import get_settings
from app.db import get_db
from app.main import app
from app.models import Base
from app.services.mock_banking import seed_customers
from app.services.recovery_service import reset_customer_lockout

get_settings.cache_clear()
settings = get_settings()
TEST_DB_URL = settings.test_database_url or settings.database_url

engine = create_engine(TEST_DB_URL, pool_pre_ping=True, poolclass=NullPool)
TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


TABLES = (
    "demo_authorizations",
    "session_challenges",
    "otp_challenges",
    "recovery_sessions",
    "customers",
)


@pytest.fixture(scope="session", autouse=True)
def prepare_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(autouse=True)
def clean_db():
    with engine.begin() as conn:
        for table in TABLES:
            conn.execute(text(f"TRUNCATE TABLE {table} RESTART IDENTITY CASCADE"))
    db = TestingSessionLocal()
    try:
        seed_customers(db)
    finally:
        db.close()
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def db_session():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def client(db_session):
    def _override_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def unlock_customer(db_session):
    def _unlock(customer_id: str = "cust-001"):
        reset_customer_lockout(db_session, customer_id)

    return _unlock
