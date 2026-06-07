"""
database.py

Database engine, session factory, and Base model setup.

KEY DECISIONS:
1. `check_same_thread=False` — SQLite requires this for FastAPI because
   requests can be handled by different threads. SQLAlchemy manages
   thread safety at the session level.

2. `autocommit=False, autoflush=False` — Explicit transaction control.
   Services call session.commit() intentionally; no silent flushes that
   could leak partial state.

3. `expire_on_commit=False` — After commit, ORM objects remain accessible
   without triggering a new SELECT. Important when returning data after
   a write without an explicit refresh.

4. Dependency injection via `get_db()` — FastAPI's `Depends(get_db)` gives
   each request its own session, automatically closed after the response.
   This is the standard FastAPI pattern.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.core.config import settings

# SQLite: check_same_thread=False is required for FastAPI's async-ish threading
connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args["check_same_thread"] = False

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    # Echo SQL in development — set to False in production
    echo=False,
)

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)

# All ORM models inherit from this Base
Base = declarative_base()


def get_db():
    """
    FastAPI dependency that provides a database session per request.
    The `finally` block guarantees the session is closed even on exceptions.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    """Create all tables. Called on app startup."""
    Base.metadata.create_all(bind=engine)
