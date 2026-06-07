"""
schemas/__init__.py

Pydantic v2 schemas for request validation and response serialization.

WHY separate schemas from ORM models?
- ORM models represent database rows (includes internal fields, lazy-loaded
  relationships, SQLAlchemy internals)
- Schemas represent what the API accepts and returns
- Decoupling means you can change the DB schema without breaking the API
  contract, and vice versa
- Security: ORM models might have sensitive fields you never want to expose

SCHEMA NAMING CONVENTION:
  <Entity>Create  → request body for POST
  <Entity>Update  → request body for PATCH (not used here, but the pattern)
  <Entity>Response → what the API returns
  <Entity>Detail  → richer response with nested data
"""

from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field, field_validator, model_validator

from app.models import RegistrationStatus


# ─────────────────────────────────────────────
# EVENT SCHEMAS
# ─────────────────────────────────────────────

class EventCreate(BaseModel):
    """
    Request body for POST /events.
    Pydantic validates types, then our custom validators enforce business rules.
    """
    name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Unique event name",
        examples=["Python Summit 2025"],
    )
    total_seats: int = Field(
        ...,
        gt=0,  # Pydantic enforces > 0 at schema level
        description="Total seats available (must be positive)",
        examples=[100],
    )
    event_date: datetime = Field(
        ...,
        description="Event date and time (must be in the future, UTC)",
        examples=["2025-12-01T10:00:00Z"],
    )

    @field_validator("event_date")
    @classmethod
    def event_date_must_be_future(cls, v: datetime) -> datetime:
        """
        Business rule: events must be in the future.
        We normalize to UTC for consistent comparison — critical when the
        API is consumed from different timezones.
        """
        # Make timezone-aware if naive (assume UTC)
        if v.tzinfo is None:
            v = v.replace(tzinfo=timezone.utc)

        now = datetime.now(timezone.utc)
        if v <= now:
            raise ValueError("event_date must be in the future")
        return v

    @field_validator("name")
    @classmethod
    def name_must_not_be_blank(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Event name cannot be blank or whitespace only")
        return stripped


class EventResponse(BaseModel):
    """
    Standard event response — includes computed fields (available_seats,
    total_registrations) that are NOT stored in the DB.
    These are injected by the service layer after querying.
    """
    id: int
    name: str
    total_seats: int
    event_date: datetime
    created_at: datetime
    available_seats: int        # Computed: total_seats - active_registrations
    total_registrations: int    # Count of ACTIVE registrations
    waitlisted_count: int       # Count of WAITLISTED registrations

    model_config = {"from_attributes": True}  # Allows ORM model → Pydantic conversion


class EventListResponse(BaseModel):
    """Paginated list of events."""
    items: list[EventResponse]
    total: int
    page: int
    limit: int
    pages: int


# ─────────────────────────────────────────────
# REGISTRATION SCHEMAS
# ─────────────────────────────────────────────

class RegistrationCreate(BaseModel):
    """Request body for POST /registrations."""
    user_name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Name of the user registering",
        examples=["Alice Khan"],
    )
    event_id: int = Field(
        ...,
        gt=0,
        description="ID of the event to register for",
        examples=[1],
    )

    @field_validator("user_name")
    @classmethod
    def user_name_strip(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("user_name cannot be blank")
        return stripped


class RegistrationResponse(BaseModel):
    """Response for a single registration."""
    id: int
    user_name: str
    event_id: int
    registered_at: datetime
    status: RegistrationStatus

    model_config = {"from_attributes": True}


class RegistrationWithEvent(RegistrationResponse):
    """Registration response enriched with event details (for list endpoints)."""
    event: Optional[EventResponse] = None


# ─────────────────────────────────────────────
# STATS SCHEMA
# ─────────────────────────────────────────────

class EventStats(BaseModel):
    """Response for GET /events/{id}/stats."""
    event_id: int
    event_name: str
    total_seats: int
    active_registrations: int
    cancelled_registrations: int
    waitlisted_registrations: int
    available_seats: int
    occupancy_rate: float = Field(
        description="Percentage of seats filled (0.0 – 100.0)",
        examples=[75.5],
    )


# ─────────────────────────────────────────────
# ERROR SCHEMA (for consistent error responses)
# ─────────────────────────────────────────────

class ErrorResponse(BaseModel):
    """Standardized error envelope returned on all 4xx/5xx responses."""
    detail: str
    error_code: Optional[str] = None
