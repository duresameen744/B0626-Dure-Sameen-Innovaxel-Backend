"""
routes/registrations.py

Registration API endpoints.

DELETE /registrations/{id} — "Cancel" semantics, not physical deletion.
HTTP DELETE is appropriate here because the *effect* from the client's
perspective is that the resource (active registration) disappears.
The underlying record is preserved (soft-delete); that's an implementation
detail invisible to the API consumer.
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import RegistrationCreate, RegistrationResponse
from app.services import RegistrationService

router = APIRouter(prefix="/registrations", tags=["Registrations"])


@router.post(
    "",
    response_model=RegistrationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a user for an event",
    responses={
        404: {"description": "Event not found"},
        409: {"description": "User already registered for this event"},
        422: {"description": "Validation error"},
    },
)
def register_user(payload: RegistrationCreate, db: Session = Depends(get_db)):
    """
    Register a user for an event.

    - If seats are available → status: ACTIVE
    - If event is full → status: WAITLISTED (bonus feature)
    - Duplicate registrations (same user + event) → 409 Conflict
    - Past events → 400 Bad Request
    """
    service = RegistrationService(db)
    return service.register(user_name=payload.user_name, event_id=payload.event_id)


@router.delete(
    "/{registration_id}",
    response_model=RegistrationResponse,
    summary="Cancel a registration",
    responses={
        404: {"description": "Registration not found"},
        409: {"description": "Registration already cancelled"},
    },
)
def cancel_registration(registration_id: int, db: Session = Depends(get_db)):
    """
    Cancel an active or waitlisted registration.

    - Registration is soft-cancelled (status → CANCELLED); never deleted.
    - If an ACTIVE registration is cancelled and waitlisted users exist,
      the earliest waitlisted user is automatically promoted to ACTIVE.
    - Cancelling an already-cancelled registration → 409 Conflict.
    """
    service = RegistrationService(db)
    return service.cancel_registration(registration_id)
