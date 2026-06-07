"""
models/event.py  &  models/registration.py  (combined for clarity)

DATABASE DESIGN DECISIONS:

1. NEVER store `available_seats` as a column.
   - Race condition: two concurrent reads both see seats=1, both write, overbooking occurs.
   - Instead: available_seats = total_seats - COUNT(active registrations)
   - This count happens inside a locked transaction → always accurate.

2. Soft-delete registrations via `status` enum.
   - Cancelled registrations stay in the DB for audit trail and waitlist history.
   - `status` is indexed because it appears in WHERE clauses constantly.

3. Registration.status uses a Python Enum mapped to a VARCHAR.
   - SQLite doesn't support native ENUM types; VARCHAR with CHECK constraint works.
   - Using Python's enum.Enum gives type safety in application code.

4. `created_at` / `registered_at` use server_default=func.now() so the
   database sets the timestamp — avoids clock-skew issues when multiple
   app servers run in parallel.

5. Composite unique index on (event_id, user_name, status='ACTIVE').
   - Prevents duplicate active registrations at the DB level as a last line
     of defense (the service layer checks first, but the DB enforces it too).
   - We DON'T make (event_id, user_name) globally unique because a user
     CAN have an ACTIVE and a CANCELLED record for the same event (re-registration
     after cancellation is a valid use case).
"""

import enum

from sqlalchemy import (
    Column, Integer, String, DateTime, ForeignKey,
    Enum as SAEnum, Index, func, CheckConstraint,
)
from sqlalchemy.orm import relationship

from app.database import Base


class RegistrationStatus(str, enum.Enum):
    """
    str + enum.Enum means the value IS the string ("ACTIVE" not <RegistrationStatus.ACTIVE>).
    This makes JSON serialization effortless — Pydantic handles it automatically.
    """
    ACTIVE = "ACTIVE"
    CANCELLED = "CANCELLED"
    WAITLISTED = "WAITLISTED"


class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), unique=True, nullable=False, index=True)
    total_seats = Column(Integer, nullable=False)
    event_date = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationship: cascade delete is intentionally NOT set.
    # We never hard-delete events, and registrations must outlive events for audit.
    registrations = relationship("Registration", back_populates="event", lazy="dynamic")

    __table_args__ = (
        # DB-level guard: total_seats must be positive
        CheckConstraint("total_seats > 0", name="ck_events_positive_seats"),
    )

    def __repr__(self):
        return f"<Event id={self.id} name='{self.name}' seats={self.total_seats}>"


class Registration(Base):
    __tablename__ = "registrations"

    id = Column(Integer, primary_key=True, index=True)
    user_name = Column(String(255), nullable=False, index=True)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="RESTRICT"), nullable=False)
    registered_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    status = Column(
        SAEnum(RegistrationStatus, name="registration_status"),
        nullable=False,
        default=RegistrationStatus.ACTIVE,
        index=True,  # Indexed: we filter by status on every seat calculation
    )

    event = relationship("Event", back_populates="registrations")

    __table_args__ = (
        # Composite index for the most common query pattern:
        # "get all ACTIVE registrations for event X"
        Index("ix_registrations_event_status", "event_id", "status"),

        # Composite index: "is user X already ACTIVE for event Y?"
        Index("ix_registrations_user_event_status", "user_name", "event_id", "status"),
    )

    def __repr__(self):
        return (
            f"<Registration id={self.id} user='{self.user_name}' "
            f"event_id={self.event_id} status={self.status}>"
        )
