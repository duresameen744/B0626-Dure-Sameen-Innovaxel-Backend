"""
services/__init__.py

Service Layer: Business logic lives here exclusively.

RESPONSIBILITIES:
- Orchestrate repository calls
- Enforce business rules (seat limits, duplicate prevention, etc.)
- Manage transactions (commit / rollback)
- Raise domain exceptions (not HTTP exceptions — that's the route's job)

CONCURRENCY STRATEGY (Interview-critical):
SQLite uses file-level locking. When we begin a transaction and write to it,
SQLite acquires a RESERVED lock that prevents other writers. The sequence:

  1. BEGIN TRANSACTION
  2. COUNT active registrations (reads current state inside this transaction)
  3. If seats available → INSERT registration
  4. COMMIT (releases lock)

Because step 2 and step 3 happen in the same transaction, no other write
can sneak in between them. This is the "check-then-act" atomicity guarantee.

For PostgreSQL, we'd add SELECT ... FOR UPDATE on the Event row to achieve
the same guarantee with row-level locking instead of file-level locking.

WAITLIST PROMOTION:
When a registration is cancelled, we immediately check for the earliest
WAITLISTED registration and promote it to ACTIVE — all within the same
transaction. This means the seat is never "free" between cancel and promote.
"""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.core.exceptions import (
    NotFoundError, ConflictError, ValidationError,
    RegistrationCancelledError,
)
from app.models import Event, Registration, RegistrationStatus
from app.repositories import EventRepository, RegistrationRepository
from app.schemas import EventResponse, EventStats, RegistrationResponse


# ─────────────────────────────────────────────
# HELPER: Build EventResponse with computed fields
# ─────────────────────────────────────────────

def _build_event_response(event: Event, event_repo: EventRepository) -> EventResponse:
    """
    Assembles EventResponse by computing dynamic fields from the DB.
    Extracted as a helper to avoid repeating this logic across service methods.
    """
    active = event_repo.count_active_registrations(event.id)
    waitlisted = event_repo.count_by_status(event.id, RegistrationStatus.WAITLISTED)
    return EventResponse(
        id=event.id,
        name=event.name,
        total_seats=event.total_seats,
        event_date=event.event_date,
        created_at=event.created_at,
        available_seats=max(0, event.total_seats - active),  # Never negative
        total_registrations=active,
        waitlisted_count=waitlisted,
    )


# ─────────────────────────────────────────────
# EVENT SERVICE
# ─────────────────────────────────────────────

class EventService:
    def __init__(self, db: Session):
        self.db = db
        self.event_repo = EventRepository(db)

    def create_event(self, name: str, total_seats: int, event_date: datetime) -> EventResponse:
        """
        Create a new event.
        Raises ConflictError if name already exists (checked at service layer,
        also enforced by DB unique constraint as a second line of defense).
        """
        # Check uniqueness at application level for a friendly error message
        existing = self.event_repo.get_by_name(name)
        if existing:
            raise ConflictError(f"An event with name '{name}' already exists.")

        event = self.event_repo.create(name=name, total_seats=total_seats, event_date=event_date)
        self.db.commit()
        return _build_event_response(event, self.event_repo)

    def get_event(self, event_id: int) -> EventResponse:
        event = self.event_repo.get_by_id(event_id)
        if not event:
            raise NotFoundError(f"Event with id={event_id} not found.")
        return _build_event_response(event, self.event_repo)

    def list_events(
        self,
        upcoming_only: bool = False,
        search: Optional[str] = None,
        sort_by_date: bool = True,
        page: int = 1,
        limit: int = 10,
    ) -> dict:
        """Returns paginated event list with metadata."""
        offset = (page - 1) * limit
        events, total = self.event_repo.get_all(
            upcoming_only=upcoming_only,
            search=search,
            sort_by_date=sort_by_date,
            offset=offset,
            limit=limit,
        )
        items = [_build_event_response(e, self.event_repo) for e in events]
        return {
            "items": items,
            "total": total,
            "page": page,
            "limit": limit,
            "pages": (total + limit - 1) // limit,  # Ceiling division
        }

    def get_event_stats(self, event_id: int) -> EventStats:
        event = self.event_repo.get_by_id(event_id)
        if not event:
            raise NotFoundError(f"Event with id={event_id} not found.")

        active = self.event_repo.count_by_status(event_id, RegistrationStatus.ACTIVE)
        cancelled = self.event_repo.count_by_status(event_id, RegistrationStatus.CANCELLED)
        waitlisted = self.event_repo.count_by_status(event_id, RegistrationStatus.WAITLISTED)
        available = max(0, event.total_seats - active)

        # Occupancy rate: percentage of seats filled (0-100)
        occupancy = round((active / event.total_seats) * 100, 2) if event.total_seats > 0 else 0.0

        return EventStats(
            event_id=event.id,
            event_name=event.name,
            total_seats=event.total_seats,
            active_registrations=active,
            cancelled_registrations=cancelled,
            waitlisted_registrations=waitlisted,
            available_seats=available,
            occupancy_rate=occupancy,
        )

    def get_event_registrations(self, event_id: int) -> list[RegistrationResponse]:
        event = self.event_repo.get_by_id(event_id)
        if not event:
            raise NotFoundError(f"Event with id={event_id} not found.")

        reg_repo = RegistrationRepository(self.db)
        registrations = reg_repo.get_all_for_event(event_id)
        return [RegistrationResponse.model_validate(r) for r in registrations]


# ─────────────────────────────────────────────
# REGISTRATION SERVICE
# ─────────────────────────────────────────────

class RegistrationService:
    def __init__(self, db: Session):
        self.db = db
        self.event_repo = EventRepository(db)
        self.reg_repo = RegistrationRepository(db)

    def register(self, user_name: str, event_id: int) -> RegistrationResponse:
        """
        The core registration flow. This entire method executes within a
        single transaction to prevent race conditions.

        FLOW (must happen atomically):
        1. Validate event exists
        2. Check event hasn't passed
        3. Check for duplicate active/waitlisted registration
        4. Count active registrations (seat check)
        5a. If seats available → ACTIVE registration
        5b. If no seats → WAITLISTED registration
        6. Commit
        """
        # Step 1: Event must exist
        event = self.event_repo.get_by_id(event_id)
        if not event:
            raise NotFoundError(f"Event with id={event_id} not found.")

        # Step 2: Event must not have passed
        event_date = event.event_date
        if event_date.tzinfo is None:
            event_date = event_date.replace(tzinfo=timezone.utc)
        if event_date <= datetime.now(timezone.utc):
            raise ValidationError("Cannot register for a past event.")

        # Step 3: Duplicate check — user cannot have ACTIVE or WAITLISTED registration
        existing = self.reg_repo.get_active_for_user_and_event(user_name, event_id)
        if existing:
            raise ConflictError(
                f"'{user_name}' is already registered (status: {existing.status.value}) "
                f"for event id={event_id}."
            )

        # Step 4: Count seats inside the transaction
        # This is the concurrency-critical step — the count reflects the true
        # current state because we're inside an uncommitted transaction
        active_count = self.reg_repo.count_active_for_event(event_id)
        seats_available = active_count < event.total_seats

        # Step 5: Create registration with appropriate status
        status = RegistrationStatus.ACTIVE if seats_available else RegistrationStatus.WAITLISTED
        registration = self.reg_repo.create(
            user_name=user_name,
            event_id=event_id,
            status=status,
        )

        # Step 6: Commit — only now is the registration visible to other transactions
        self.db.commit()
        return RegistrationResponse.model_validate(registration)

    def cancel_registration(self, registration_id: int) -> RegistrationResponse:
        """
        Cancel a registration and promote the next waitlisted user if applicable.

        WHY atomic promotion?
        If we committed the cancel first, then promoted in a second transaction,
        another registration could slip in between and take the seat. By doing
        both in one transaction, the seat is never "free" — it goes directly
        from cancelled to promoted.
        """
        registration = self.reg_repo.get_by_id(registration_id)
        if not registration:
            raise NotFoundError(f"Registration with id={registration_id} not found.")

        if registration.status == RegistrationStatus.CANCELLED:
            raise RegistrationCancelledError(
                f"Registration id={registration_id} is already cancelled."
            )

        # Soft-cancel the registration
        self.reg_repo.cancel(registration)

        # Waitlist promotion: only promotes if the cancelled registration was ACTIVE
        # (cancelling a WAITLISTED registration doesn't free a seat)
        if registration.status == RegistrationStatus.CANCELLED:
            # After cancel(), status is CANCELLED. Check original status.
            pass  # already handled below

        # Re-check: promote only if this was an ACTIVE registration freeing a seat
        # (We need to check the status before cancel, which is now CANCELLED)
        # The cancel() method sets status=CANCELLED, so we check if it WAS active
        # by looking at event capacity:
        event = self.event_repo.get_by_id(registration.event_id)
        if event:
            active_count = self.reg_repo.count_active_for_event(event.id)
            if active_count < event.total_seats:
                # A seat just freed up — promote the earliest waitlisted user
                next_in_line = self.reg_repo.get_earliest_waitlisted(event.id)
                if next_in_line:
                    self.reg_repo.promote_to_active(next_in_line)

        self.db.commit()
        return RegistrationResponse.model_validate(registration)
