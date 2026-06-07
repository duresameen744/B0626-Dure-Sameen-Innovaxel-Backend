"""
core/exceptions.py

Custom exception hierarchy for the application.

WHY a custom hierarchy?
- Lets service-layer raise domain errors (EventFull, DuplicateRegistration)
  without knowing anything about HTTP
- Route handlers map these to correct HTTP status codes in one place
- Easy to extend: add a new exception, handle it in the global handler
- Keeps business logic clean — no FastAPI imports in services
"""


class AppError(Exception):
    """Base class for all application errors."""
    pass


class NotFoundError(AppError):
    """Resource does not exist."""
    pass


class ConflictError(AppError):
    """Resource already exists or conflicts with current state."""
    pass


class ValidationError(AppError):
    """Business-rule validation failed (distinct from Pydantic schema errors)."""
    pass


class EventFullError(AppError):
    """All seats are taken and no waitlist option is available."""
    pass


class RegistrationCancelledError(AppError):
    """Attempted operation on an already-cancelled registration."""
    pass
