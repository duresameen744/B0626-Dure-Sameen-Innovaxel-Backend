# Event Registration System

A production-quality **Event Registration System API** with a modern React dashboard, built as a backend internship assessment for Innovaxel.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Folder Structure](#folder-structure)
- [Features](#features)
- [Design Decisions](#design-decisions)
- [Setup — Running Locally](#setup--running-locally)
- [Setup — Running with Docker](#setup--running-with-docker)
- [API Reference](#api-reference)
- [Known Tradeoffs](#known-tradeoffs)

---

## Project Overview

This system allows users to create events with seat limits and register for them. It enforces business rules like overbooking prevention, duplicate registration blocking, soft cancellation with automatic waitlist promotion, and race condition safety — all within a clean layered architecture.

The project ships with:
- A **FastAPI backend** with SQLite, full Swagger docs, and pytest test suite
- A **React + TypeScript frontend** dashboard with search, pagination, and real-time seat tracking

---

## Architecture

```
HTTP Request
     │
     ▼
 FastAPI Route          (routes/)      → validates HTTP, delegates to service
     │
     ▼
 Service Layer          (services/)    → business logic, rules, transactions
     │
     ▼
 Repository Layer       (repositories/)→ database queries, no business logic
     │
     ▼
 SQLAlchemy ORM         (models/)      → Python classes mapped to DB tables
     │
     ▼
 SQLite Database        (.db file)     → persistent file-based storage
```

**Why this layering?**
- Routes know nothing about the database — they only speak HTTP
- Services know nothing about HTTP — they only enforce business rules
- Repositories know nothing about business rules — they only run queries
- This separation means each layer can be tested, swapped, or scaled independently

---

## Tech Stack

### Backend
| Tool | Version | Purpose |
|---|---|---|
| Python | 3.12+ | Language |
| FastAPI | 0.115.5 | Web framework |
| SQLAlchemy | 2.0.36 | ORM |
| SQLite | built-in | Database |
| Pydantic | 2.10.3 | Schema validation |
| Alembic | 1.14.0 | DB migrations |
| Pytest | 8.3.4 | Unit testing |
| Uvicorn | 0.32.1 | ASGI server |

### Frontend
| Tool | Version | Purpose |
|---|---|---|
| React | 18.2 | UI framework |
| TypeScript | 5.3 | Type safety |
| Vite | 5.0 | Build tool |
| TailwindCSS | 3.4 | Styling |
| Radix UI | various | Accessible components |
| TanStack Query | 5.0 | Server state management |
| Axios | 1.6 | HTTP client |
| React Router | 6.0 | Client-side routing |

---

## Folder Structure

```
/
├── Backend/
│   ├── app/
│   │   ├── main.py               # FastAPI app, CORS, exception handlers
│   │   ├── database.py           # SQLAlchemy engine and session setup
│   │   ├── core/
│   │   │   ├── config.py         # App settings via Pydantic BaseSettings
│   │   │   └── exceptions.py     # Custom domain exceptions
│   │   ├── models/
│   │   │   └── __init__.py       # Event and Registration SQLAlchemy models
│   │   ├── schemas/
│   │   │   └── __init__.py       # Pydantic request/response schemas
│   │   ├── services/
│   │   │   └── __init__.py       # Business logic layer
│   │   ├── repositories/
│   │   │   └── __init__.py       # Database query layer
│   │   └── routes/
│   │       ├── events.py         # Event endpoints
│   │       └── registrations.py  # Registration endpoints
│   ├── tests/                    # Pytest test suite
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── docker-compose.yml
│   └── event_registration.db     # SQLite database file (auto-created)
│
└── Frontend/
    ├── src/
    │   ├── pages/
    │   │   ├── DashboardPage.tsx
    │   │   ├── EventsPage.tsx
    │   │   ├── EventDetailPage.tsx
    │   │   └── RegisterPage.tsx
    │   ├── components/
    │   │   ├── events/
    │   │   ├── registrations/
    │   │   ├── layout/
    │   │   └── ui/
    │   ├── hooks/
    │   │   └── useEvents.ts
    │   ├── lib/
    │   │   ├── api.ts            # Axios client, all API calls
    │   │   └── utils.ts
    │   └── types/
    │       └── index.ts          # TypeScript interfaces
    ├── package.json
    └── vite.config.ts
```

---

## Features

### Core
- Create events with name, total seats, and future date
- Register users for events with timestamp tracking
- Cancel registrations (soft delete — history preserved)
- View all events with available seat count calculated live

### Business Rules
- Event names must be unique
- Seat count must be positive
- Event date must be in the future
- A user cannot register twice for the same event
- A cancelled registration frees the seat automatically

### Bonus
- **Waitlist system** — when an event is full, users join the waitlist; cancelling a seat automatically promotes the earliest waitlisted user
- **Race condition protection** — seat checks and registration inserts happen inside a single database transaction to prevent overbooking under concurrent load
- **Statistics endpoint** — occupancy rate, active/cancelled/waitlisted counts per event
- **Search** — `GET /events?search=python`
- **Pagination** — `GET /events?page=1&limit=10`
- **Sorting & filtering** — sort by date, filter upcoming events only
- **Swagger UI** — full interactive API docs at `/docs`
- **Unit tests** — covers creation, duplicates, full events, cancellation, waitlist promotion

---

## Design Decisions

### 1. Available seats are never stored
`available_seats` is always calculated as:
```
available_seats = total_seats - COUNT(active registrations)
```
Storing it as a column would require keeping it in sync on every registration and cancellation — a classic source of data inconsistency bugs. Computing it from the source of truth (the registrations table) is always accurate.

### 2. Registrations are soft-deleted
Cancelled registrations stay in the database with `status = CANCELLED`. This preserves audit history and allows the waitlist promotion logic to work correctly. Nothing is ever physically deleted.

### 3. Race conditions handled via transactions
The registration flow — check seats → check duplicate → insert — runs inside a single SQLAlchemy transaction with `SELECT FOR UPDATE` semantics. Without this, two simultaneous requests could both pass the seat check and both insert, causing overbooking.

### 4. Custom exception classes, not HTTPException in services
The service layer raises domain exceptions (`EventFullError`, `NotFoundError`, etc.) and the `main.py` exception handlers map them to HTTP status codes. This keeps services completely decoupled from FastAPI — they could be reused in a CLI or background job without modification.

### 5. SQLite for this assessment
SQLite requires zero infrastructure setup, is file-based and portable, and fully supports transactions. To switch to PostgreSQL in production, only the connection string in `database.py` needs to change — the ORM layer abstracts everything else.

---

## Setup — Running Locally

### Prerequisites
- Python 3.12+
- Node.js 18+
- Git

### Backend

```bash
# 1. Navigate to the Backend folder
cd Backend

# 2. Create and activate a virtual environment
python -m venv venv

# Windows
venv\Scripts\activate

# Mac/Linux
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Start the server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Backend is now live at: http://localhost:8000
Swagger docs at: http://localhost:8000/docs

### Frontend

```bash
# 1. Navigate to the Frontend folder
cd Frontend

# 2. Install dependencies
npm install

# 3. Start the dev server
npm run dev
```

Frontend is now live at: http://localhost:5173

> **Note:** The frontend expects the backend at `http://localhost:8000`. If you change the backend port, create a `.env` file in the Frontend folder:
> ```
> VITE_API_URL=http://localhost:YOUR_PORT
> ```

### Running Tests

```bash
cd Backend
pytest tests/ -v
```

---

## Setup — Running with Docker

```bash
# From the Backend folder
cd Backend

# Build and start
docker-compose up --build

# Run in background
docker-compose up --build -d

# Stop
docker-compose down
```

Backend available at: http://localhost:8000

---

## API Reference

### Events

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/events` | Create a new event |
| `GET` | `/events` | List all events (supports search, pagination, sorting) |
| `GET` | `/events/{id}` | Get a single event |
| `GET` | `/events/{id}/registrations` | Get all registrations for an event |
| `GET` | `/events/{id}/stats` | Get event statistics |

### Registrations

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/registrations` | Register a user for an event |
| `DELETE` | `/registrations/{id}` | Cancel a registration |

### Query Parameters for `GET /events`

| Parameter | Type | Description |
|---|---|---|
| `search` | string | Filter events by name |
| `upcoming_only` | boolean | Show only future events |
| `sort_by_date` | boolean | Sort by event date ascending |
| `page` | integer | Page number (default: 1) |
| `limit` | integer | Results per page (default: 10) |

### Example Requests

**Create an event**
```bash
curl -X POST http://localhost:8000/events \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Python Workshop Lahore",
    "total_seats": 50,
    "event_date": "2026-12-01T10:00:00"
  }'
```

**Register for an event**
```bash
curl -X POST http://localhost:8000/registrations \
  -H "Content-Type: application/json" \
  -d '{
    "user_name": "Dure Sameen",
    "event_id": 1
  }'
```

**Cancel a registration**
```bash
curl -X DELETE http://localhost:8000/registrations/1
```

**Search events**
```bash
curl "http://localhost:8000/events?search=python&upcoming_only=true&sort_by_date=true"
```

**Get event stats**
```bash
curl http://localhost:8000/events/1/stats
```

### Example Responses

**Event created — 201**
```json
{
  "id": 1,
  "name": "Python Workshop Lahore",
  "total_seats": 50,
  "event_date": "2026-12-01T10:00:00",
  "created_at": "2026-06-07T14:30:00",
  "available_seats": 50,
  "active_registrations": 0
}
```

**Event full — 409**
```json
{
  "detail": "Event is full. Registration added to waitlist.",
  "error_code": "EVENT_FULL"
}
```

**Duplicate registration — 409**
```json
{
  "detail": "User is already registered for this event.",
  "error_code": "CONFLICT"
}
```

---

## Known Tradeoffs

| Decision | Tradeoff |
|---|---|
| User identified by `user_name` string | Two people with the same name cannot both register for one event. Production fix: add a `users` table with unique email as identity. |
| No authentication | Any client can create events or cancel registrations. Production fix: JWT auth with organizer vs participant roles. |
| SQLite | Not suitable for high-concurrency production traffic. Swap connection string to PostgreSQL with no other code changes needed. |
| Single `.db` file | Data is local to the machine. Production fix: mount a persistent volume (Docker) or use a managed database service. |

---

## Author

**Dure Sameen** — BS Data Science, PUCIT Lahore  
Assessment: Innovaxel Backend Internship — B0626
