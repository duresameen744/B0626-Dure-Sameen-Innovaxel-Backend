"""
main.py

FastAPI application entry point.

GLOBAL EXCEPTION HANDLER:
Maps domain exceptions (raised in service layer) to HTTP responses.
This keeps routes and services completely free of HTTP knowledge.

Pattern:
  Service raises NotFoundError("Event not found")
  → Exception handler catches it
  → Returns JSONResponse(status_code=404, content={"detail": "Event not found"})

This is cleaner than importing HTTPException in every service.
"""

from contextlib import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.exceptions import (
    AppError, ConflictError, NotFoundError, ValidationError,
    EventFullError, RegistrationCancelledError,
)
from app.database import create_tables
from app.routes.events import router as events_router
from app.routes.registrations import router as registrations_router


# ─────────────────────────────────────────────
# Lifespan (startup/shutdown)
# ─────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Modern FastAPI lifespan: replaces deprecated @on_event."""
    create_tables()
    yield
    # Shutdown logic here if needed (e.g., close connection pools)


# ─────────────────────────────────────────────
# App Instance
# ─────────────────────────────────────────────

app = FastAPI(
    title=settings.APP_TITLE,
    version=settings.APP_VERSION,
    description=settings.APP_DESCRIPTION,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─────────────────────────────────────────────
# Global Exception Handlers
# ─────────────────────────────────────────────

@app.exception_handler(NotFoundError)
async def not_found_handler(request: Request, exc: NotFoundError):
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": str(exc), "error_code": "NOT_FOUND"},
    )


@app.exception_handler(ConflictError)
async def conflict_handler(request: Request, exc: ConflictError):
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail": str(exc), "error_code": "CONFLICT"},
    )


@app.exception_handler(ValidationError)
async def validation_handler(request: Request, exc: ValidationError):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": str(exc), "error_code": "VALIDATION_ERROR"},
    )


@app.exception_handler(EventFullError)
async def event_full_handler(request: Request, exc: EventFullError):
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail": str(exc), "error_code": "EVENT_FULL"},
    )


@app.exception_handler(RegistrationCancelledError)
async def already_cancelled_handler(request: Request, exc: RegistrationCancelledError):
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail": str(exc), "error_code": "ALREADY_CANCELLED"},
    )


# ─────────────────────────────────────────────
# Routers
# ─────────────────────────────────────────────

app.include_router(events_router)
app.include_router(registrations_router)


# ─────────────────────────────────────────────
# Health Check
# ─────────────────────────────────────────────

@app.get("/health", tags=["Health"])
def health_check():
    """Simple liveness probe for load balancers / Docker healthcheck."""
    return {"status": "healthy", "version": settings.APP_VERSION}
