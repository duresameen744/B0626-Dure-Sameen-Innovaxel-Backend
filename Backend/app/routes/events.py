"""
routes/events.py

Event API endpoints.

ROUTE RESPONSIBILITY: Only HTTP concerns.
- Parse query params / path params
- Call the service
- Map domain exceptions → HTTP status codes
- Return the correct status code + response body

The global exception handler in main.py handles the exception → HTTP mapping,
so routes stay clean. But explicit try/except is shown here for clarity.
"""

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.database import get_db
from app.schemas import (
    EventCreate, EventListResponse, EventResponse, EventStats,
    RegistrationResponse,
)
from app.services import EventService

router = APIRouter(prefix="/events", tags=["Events"])


@router.post(
    "",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new event",
    responses={
        409: {"description": "Event name already exists"},
        422: {"description": "Validation error (past date, non-positive seats, etc.)"},
    },
)
def create_event(payload: EventCreate, db: Session = Depends(get_db)):
    """
    Create a new event. Event name must be unique and date must be in the future.
    """
    service = EventService(db)
    return service.create_event(
        name=payload.name,
        total_seats=payload.total_seats,
        event_date=payload.event_date,
    )


@router.get(
    "",
    response_model=EventListResponse,
    summary="List all events",
)
def list_events(
    upcoming_only: bool = Query(False, description="Only show future events"),
    search: Optional[str] = Query(None, description="Filter by event name (case-insensitive)"),
    sort_by_date: bool = Query(True, description="Sort results by event date ascending"),
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    limit: int = Query(
        settings.DEFAULT_PAGE_SIZE,
        ge=1,
        le=settings.MAX_PAGE_SIZE,
        description=f"Results per page (max {settings.MAX_PAGE_SIZE})",
    ),
    db: Session = Depends(get_db),
):
    """
    List events with optional filtering, search, and pagination.

    - `upcoming_only=true` → only events with a future date
    - `search=python` → events whose name contains 'python'
    - `page` + `limit` → standard offset pagination
    """
    service = EventService(db)
    result = service.list_events(
        upcoming_only=upcoming_only,
        search=search,
        sort_by_date=sort_by_date,
        page=page,
        limit=limit,
    )
    return EventListResponse(**result)


@router.get(
    "/{event_id}",
    response_model=EventResponse,
    summary="Get event by ID",
    responses={404: {"description": "Event not found"}},
)
def get_event(event_id: int, db: Session = Depends(get_db)):
    """Retrieve a single event with current seat availability."""
    service = EventService(db)
    return service.get_event(event_id)


@router.get(
    "/{event_id}/registrations",
    response_model=list[RegistrationResponse],
    summary="Get all active registrations for an event",
    responses={404: {"description": "Event not found"}},
)
def get_event_registrations(event_id: int, db: Session = Depends(get_db)):
    """
    Returns all ACTIVE and WAITLISTED registrations for an event.
    Cancelled registrations are excluded from this view (but stored in DB).
    """
    service = EventService(db)
    return service.get_event_registrations(event_id)


@router.get(
    "/{event_id}/stats",
    response_model=EventStats,
    summary="Get event statistics",
    responses={404: {"description": "Event not found"}},
)
def get_event_stats(event_id: int, db: Session = Depends(get_db)):
    """
    Returns detailed statistics: occupancy rate, seat breakdown, waitlist count.
    """
    service = EventService(db)
    return service.get_event_stats(event_id)
