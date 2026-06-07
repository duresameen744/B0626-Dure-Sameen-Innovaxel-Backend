# Event Registration System API

A production-quality REST API for managing events and user registrations, built as a backend engineering assessment.

---

## Project Overview

This API allows organizers to create events with limited seats, and users to register for them. It handles the full registration lifecycle including waitlisting, cancellation, and automatic waitlist promotion — all with concurrency-safe seat management.

**Key capabilities:**
- Create events with unique names, future dates, and seat limits
- Register users with ACTIVE/WAITLISTED status based on availability
- Cancel registrations with automatic FIFO waitlist promotion
- View events with real-time seat availability (never stored, always computed)
- Search, filter, paginate events
- Full registration history preserved (soft-delete only)

---

## Architecture

```
app/
├── main.py              # FastAPI app, global exception handlers, lifespan
├── database.py          # Engine, session factory, Base, get_db dependency
├── core/
│   ├── config.py        # Pydantic settings (env-var driven)
│   └── exceptions.py    # Domain exception hierarchy (no HTTP knowledge)
├── models/
│   └── __init__.py      # SQLAlchemy ORM models: Event, Registration, RegistrationStatus
├── schemas/
│   └── __init__.py      # Pydantic v2 request/response schemas
├── repositories/
│   └── __init__.py      # All raw DB queries (EventRepository, RegistrationRepository)
├── services/
│   └── __init__.py      # Business logic (EventService, RegistrationService)
└── routes/
    ├── events.py         # GET/POST /events, /events/{id}, /events/{id}/stats
    └── registrations.py  # POST/DELETE /registrations
```

### Layer Responsibilities

| Layer | Knows About | Does Not Know About |
|-------|-------------|---------------------|
| Routes | HTTP (status codes, request parsing) | Business rules |
| Services | Business rules, orchestration | HTTP, raw SQL |
| Repositories | SQLAlchemy ORM, raw queries | Business rules |
| Schemas | Pydantic validation | Database |
| Models | SQLAlchemy columns | API contracts |

---

## Key Design Decisions

### 1. Never store `available_seats`
Storing a seat counter creates race conditions: two concurrent requests both read `seats = 1`, both decrement, both succeed — overbooking occurs.

**Solution:** `available_seats = total_seats - COUNT(ACTIVE registrations)` computed inside a transaction.

### 2. Soft-delete registrations
Cancelled registrations retain their row with `status = CANCELLED`. This provides:
- Full audit trail
- Waitlist promotion history
- Ability to show cancellation stats

### 3. Waitlist system
When an event is full, new registrations get `status = WAITLISTED`. When an ACTIVE registration is cancelled, the earliest WAITLISTED user is promoted — atomically in the same transaction. The seat is never "free" between cancel and promote.

### 4. Custom exception hierarchy
Services raise domain exceptions (`NotFoundError`, `ConflictError`) with no HTTP knowledge. A global exception handler in `main.py` maps these to HTTP status codes. This keeps business logic clean and portable.

### 5. SQLite concurrency with StaticPool in tests
SQLite uses file-level locking. The `SELECT ... COUNT ... INSERT` registration sequence runs in one transaction, preventing overbooking. In tests, `StaticPool` forces all threads to share one connection, making in-memory SQLite visible across threads.

---

## Setup Instructions

### Prerequisites
- Python 3.12+
- pip

### Local Setup

```bash
# Clone the repository
git clone <repo-url>
cd event_registration

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the API
uvicorn app.main:app --reload --port 8000
```

The API will be available at `http://localhost:8000`

Swagger UI: `http://localhost:8000/docs`

ReDoc: `http://localhost:8000/redoc`

---

## Running with Docker

```bash
# Build and start
docker compose up --build

# Or build manually
docker build -t event-registration-api .
docker run -p 8000:8000 -v $(pwd)/data:/data event-registration-api
```

---

## Running Tests

```bash
# All tests
pytest

# With verbose output
pytest -v

# Specific test class
pytest tests/test_api.py::TestCancellation -v
```

Expected output: **29 tests, all passing**

---

## API Reference

### Events

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/events` | Create a new event |
| `GET` | `/events` | List events (with search, filter, pagination) |
| `GET` | `/events/{id}` | Get single event with seat availability |
| `GET` | `/events/{id}/registrations` | List active registrations for an event |
| `GET` | `/events/{id}/stats` | Get event statistics |

### Registrations

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/registrations` | Register a user (ACTIVE or WAITLISTED) |
| `DELETE` | `/registrations/{id}` | Cancel a registration |

### Other

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check |

---

## API Examples

### Create an Event

```bash
curl -X POST http://localhost:8000/events \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Python Summit 2025",
    "total_seats": 100,
    "event_date": "2099-09-15T10:00:00Z"
  }'
```

Response `201`:
```json
{
  "id": 1,
  "name": "Python Summit 2025",
  "total_seats": 100,
  "event_date": "2099-09-15T10:00:00Z",
  "created_at": "2025-01-01T08:00:00Z",
  "available_seats": 100,
  "total_registrations": 0,
  "waitlisted_count": 0
}
```

### Register a User

```bash
curl -X POST http://localhost:8000/registrations \
  -H "Content-Type: application/json" \
  -d '{"user_name": "Alice Khan", "event_id": 1}'
```

Response `201`:
```json
{
  "id": 1,
  "user_name": "Alice Khan",
  "event_id": 1,
  "registered_at": "2025-01-01T08:05:00Z",
  "status": "ACTIVE"
}
```

### List Events with Search + Pagination

```bash
curl "http://localhost:8000/events?search=python&upcoming_only=true&page=1&limit=5"
```

### Cancel a Registration

```bash
curl -X DELETE http://localhost:8000/registrations/1
```

### Get Event Stats

```bash
curl http://localhost:8000/events/1/stats
```

Response:
```json
{
  "event_id": 1,
  "event_name": "Python Summit 2025",
  "total_seats": 100,
  "active_registrations": 75,
  "cancelled_registrations": 5,
  "waitlisted_registrations": 3,
  "available_seats": 25,
  "occupancy_rate": 75.0
}
```

---

## HTTP Status Codes

| Code | Meaning |
|------|---------|
| 200 | Success (GET, DELETE) |
| 201 | Created (POST) |
| 400 | Business validation error (past event date, etc.) |
| 404 | Resource not found |
| 409 | Conflict (duplicate name, duplicate registration, already cancelled) |
| 422 | Schema validation error (missing fields, wrong types) |

---

## Trade-offs & Known Limitations

| Concern | Current Approach | Production Alternative |
|---------|-----------------|----------------------|
| Database | SQLite (file lock) | PostgreSQL (row-level locks) |
| Concurrency | Transaction-based count | SELECT FOR UPDATE on Event row |
| Auth | None | JWT / OAuth2 |
| Pagination | Offset-based | Cursor-based (better for large datasets) |
| Waitlist | FIFO by registered_at | Priority queue with tiebreaking |
| Seat counter | COUNT query per request | Redis atomic counter (high-traffic) |
