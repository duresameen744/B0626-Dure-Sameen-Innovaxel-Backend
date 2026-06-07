"""
tests/conftest.py

Pytest fixtures shared across all test modules.

KEY FIX: The TestClient runs in a different thread than the test.
The in-memory SQLite database is per-connection — different threads
get different connections and see different data.

SOLUTION: Use a file-based SQLite test database (test.db) instead of
in-memory. This ensures all threads (test + TestClient worker) see the
same data. The file is deleted after each test for isolation.

Alternative approach: use a shared connection with StaticPool, which
forces all threads to use the same connection.
"""

import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, StaticPool
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app

# StaticPool: forces SQLAlchemy to use the same connection across all threads.
# This is the correct pattern for in-memory SQLite + multi-threaded test clients.
TEST_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,  # KEY: single shared connection for all threads
)

TestingSessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


@pytest.fixture(scope="function")
def db():
    """
    Provide a fresh database for each test.
    StaticPool ensures the same connection (and thus data) is shared
    between the test function and the TestClient's worker threads.
    """
    # Import models to register them with Base.metadata
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db):
    """
    Provide a TestClient with the test database injected.
    FastAPI's dependency override replaces `get_db` for the duration of the test.
    """
    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# ─────────────────────────────────────────────
# Shared test data helpers
# ─────────────────────────────────────────────

FUTURE_DATE = "2099-12-01T10:00:00Z"
PAST_DATE = "2000-01-01T10:00:00Z"


def make_event_payload(
    name: str = "Test Event",
    total_seats: int = 10,
    event_date: str = FUTURE_DATE,
) -> dict:
    return {"name": name, "total_seats": total_seats, "event_date": event_date}


def make_registration_payload(user_name: str, event_id: int) -> dict:
    return {"user_name": user_name, "event_id": event_id}
