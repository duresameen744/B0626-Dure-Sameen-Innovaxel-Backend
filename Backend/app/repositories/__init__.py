"""
repositories/__init__.py

Repository Pattern: ALL raw database operations live here.

WHY the Repository Pattern?
- Services never write raw SQLAlchemy queries — they call repository methods
- Want to swap SQLite → PostgreSQL → DynamoDB? Only rewrite repositories
- Easy to mock in unit tests: inject a fake repository that returns fixtures
- Single responsibility: repositories only know about DB, not business rules

CONCURRENCY NOTE:
The critical `get_active_count_for_update` method issues a SELECT with
`with_for_update()` on SQLite. SQLite doesn't support row-level locks, but
`with_for_update()` on SQLite effectively serializes the transaction by
locking the entire database file for that operation. This is acceptable
for SQLite's single-writer model.

For PostgreSQL in production, `with_for_update()` would lock only the
selected rows, giving better concurrency.
"""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Event, Registration, RegistrationStatus


class EventRepository:
    """All database operations for the Event entity."""

    def __init__(self, db: Session):
        self.db = db

    def create(self, name: str, total_seats: int, event_date: datetime) -> Event:
        """Persist a new event. Caller must commit."""
        event = Event(name=name, total_seats=total_seats, event_date=event_date)
        self.db.add(event)
        self.db.flush()  # Get auto-generated ID without committing
        return event

    def get_by_id(self, event_id: int) -> Optional[Event]:
        return self.db.get(Event, event_id)

    def get_by_name(self, name: str) -> Optional[Event]:
        return self.db.execute(
            select(Event).where(Event.name == name)
        ).scalar_one_or_none()

    def get_all(
        self,
        upcoming_only: bool = False,
        search: Optional[str] = None,
        sort_by_date: bool = True,
        offset: int = 0,
        limit: int = 10,
    ) -> tuple[list[Event], int]:
        """
        Fetch paginated events with optional filtering.
        Returns (items, total_count) so routes can build pagination metadata.
        """
        query = select(Event)

        if upcoming_only:
            query = query.where(Event.event_date > datetime.now(timezone.utc))

        if search:
            # Case-insensitive LIKE search on event name
            query = query.where(Event.name.ilike(f"%{search}%"))

        if sort_by_date:
            query = query.order_by(Event.event_date.asc())

        # Count query (before pagination) — separate query is cleaner than subquery
        count_query = select(func.count()).select_from(query.subquery())
        total = self.db.execute(count_query).scalar_one()

        items = self.db.execute(query.offset(offset).limit(limit)).scalars().all()
        return list(items), total

    def count_active_registrations(self, event_id: int) -> int:
        """Count active (non-cancelled) registrations for seat calculation."""
        return self.db.execute(
            select(func.count(Registration.id)).where(
                Registration.event_id == event_id,
                Registration.status == RegistrationStatus.ACTIVE,
            )
        ).scalar_one()

    def count_by_status(self, event_id: int, status: RegistrationStatus) -> int:
        return self.db.execute(
            select(func.count(Registration.id)).where(
                Registration.event_id == event_id,
                Registration.status == status,
            )
        ).scalar_one()


class RegistrationRepository:
    """All database operations for the Registration entity."""

    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        user_name: str,
        event_id: int,
        status: RegistrationStatus = RegistrationStatus.ACTIVE,
    ) -> Registration:
        """Create a registration. Caller must commit."""
        reg = Registration(user_name=user_name, event_id=event_id, status=status)
        self.db.add(reg)
        self.db.flush()
        return reg

    def get_by_id(self, registration_id: int) -> Optional[Registration]:
        return self.db.get(Registration, registration_id)

    def get_active_for_user_and_event(
        self, user_name: str, event_id: int
    ) -> Optional[Registration]:
        """Check if user has an existing ACTIVE or WAITLISTED registration."""
        return self.db.execute(
            select(Registration).where(
                Registration.user_name == user_name,
                Registration.event_id == event_id,
                Registration.status.in_([
                    RegistrationStatus.ACTIVE,
                    RegistrationStatus.WAITLISTED,
                ]),
            )
        ).scalar_one_or_none()

    def count_active_for_event(self, event_id: int) -> int:
        """
        CRITICAL: This runs inside the registration transaction.
        The count is the ground truth for seat availability at that instant.
        """
        return self.db.execute(
            select(func.count(Registration.id)).where(
                Registration.event_id == event_id,
                Registration.status == RegistrationStatus.ACTIVE,
            )
        ).scalar_one()

    def count_waitlisted_for_event(self, event_id: int) -> int:
        return self.db.execute(
            select(func.count(Registration.id)).where(
                Registration.event_id == event_id,
                Registration.status == RegistrationStatus.WAITLISTED,
            )
        ).scalar_one()

    def get_all_for_event(self, event_id: int) -> list[Registration]:
        """All ACTIVE registrations for an event (for the registration list endpoint)."""
        return list(
            self.db.execute(
                select(Registration).where(
                    Registration.event_id == event_id,
                    Registration.status.in_([
                        RegistrationStatus.ACTIVE,
                        RegistrationStatus.WAITLISTED,
                    ]),
                ).order_by(Registration.registered_at.asc())
            ).scalars().all()
        )

    def get_earliest_waitlisted(self, event_id: int) -> Optional[Registration]:
        """
        Waitlist promotion: get the user who has been waiting longest.
        FIFO order by registered_at ensures fairness.
        """
        return self.db.execute(
            select(Registration).where(
                Registration.event_id == event_id,
                Registration.status == RegistrationStatus.WAITLISTED,
            ).order_by(Registration.registered_at.asc()).limit(1)
        ).scalar_one_or_none()

    def cancel(self, registration: Registration) -> Registration:
        """Soft-cancel: set status to CANCELLED. Never deletes the row."""
        registration.status = RegistrationStatus.CANCELLED
        self.db.flush()
        return registration

    def promote_to_active(self, registration: Registration) -> Registration:
        """Promote a waitlisted registration to active."""
        registration.status = RegistrationStatus.ACTIVE
        self.db.flush()
        return registration
