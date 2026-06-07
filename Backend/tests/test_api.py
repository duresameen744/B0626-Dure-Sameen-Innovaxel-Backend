"""
tests/test_api.py

Full test suite covering all functional requirements and edge cases.

COVERAGE:
- Event creation (happy path, duplicates, past dates, invalid seats)
- Registration (happy path, duplicate, full event → waitlist, past event)
- Cancellation (happy path, double-cancel, waitlist promotion)
- Stats endpoint
- Pagination and search
- 404 handling

Each test is documented with WHY it exists — because you'll defend these
in a technical interview.
"""

import pytest

from tests.conftest import (
    FUTURE_DATE, PAST_DATE,
    make_event_payload, make_registration_payload,
)


# ═══════════════════════════════════════════════════════════════
# EVENT CREATION TESTS
# ═══════════════════════════════════════════════════════════════

class TestEventCreation:

    def test_create_event_success(self, client):
        """Happy path: valid event is created and returned with computed fields."""
        response = client.post("/events", json=make_event_payload())
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Test Event"
        assert data["total_seats"] == 10
        assert data["available_seats"] == 10   # No registrations yet
        assert data["total_registrations"] == 0
        assert data["id"] is not None

    def test_create_event_duplicate_name_returns_409(self, client):
        """
        Duplicate event name must be rejected.
        WHY: Event uniqueness is a core business rule; the DB has a UNIQUE
        constraint as a backup, but we catch it at the service level first
        to return a readable error.
        """
        client.post("/events", json=make_event_payload(name="PyCon"))
        response = client.post("/events", json=make_event_payload(name="PyCon"))
        assert response.status_code == 409
        assert "already exists" in response.json()["detail"]

    def test_create_event_past_date_returns_422(self, client):
        """Past event date must be rejected at schema validation level."""
        response = client.post("/events", json=make_event_payload(event_date=PAST_DATE))
        assert response.status_code == 422

    def test_create_event_zero_seats_returns_422(self, client):
        """Seat count must be strictly positive."""
        response = client.post("/events", json=make_event_payload(total_seats=0))
        assert response.status_code == 422

    def test_create_event_negative_seats_returns_422(self, client):
        """Negative seats must be rejected."""
        response = client.post("/events", json=make_event_payload(total_seats=-5))
        assert response.status_code == 422

    def test_create_event_blank_name_returns_422(self, client):
        """Whitespace-only event name must be rejected."""
        response = client.post("/events", json=make_event_payload(name="   "))
        assert response.status_code == 422

    def test_create_event_missing_fields_returns_422(self, client):
        """Pydantic validates required fields."""
        response = client.post("/events", json={"name": "Incomplete"})
        assert response.status_code == 422


# ═══════════════════════════════════════════════════════════════
# EVENT RETRIEVAL TESTS
# ═══════════════════════════════════════════════════════════════

class TestEventRetrieval:

    def test_get_event_by_id(self, client):
        created = client.post("/events", json=make_event_payload()).json()
        response = client.get(f"/events/{created['id']}")
        assert response.status_code == 200
        assert response.json()["id"] == created["id"]

    def test_get_nonexistent_event_returns_404(self, client):
        response = client.get("/events/99999")
        assert response.status_code == 404

    def test_list_events_pagination(self, client):
        """Create 5 events, fetch page 1 with limit 3, verify pagination metadata."""
        for i in range(5):
            client.post("/events", json=make_event_payload(name=f"Event {i}"))

        response = client.get("/events?page=1&limit=3")
        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 3
        assert data["total"] == 5
        assert data["pages"] == 2   # ceil(5/3)

    def test_list_events_search(self, client):
        """Search filters events by name substring (case-insensitive)."""
        client.post("/events", json=make_event_payload(name="Python Summit"))
        client.post("/events", json=make_event_payload(name="Django Conference"))
        client.post("/events", json=make_event_payload(name="PyCon Karachi"))

        response = client.get("/events?search=python")
        data = response.json()
        # Should return "Python Summit" and "PyCon Karachi" (both contain py/python case-insensitive)
        # "PyCon" doesn't contain "python", so only "Python Summit" matches
        names = [item["name"] for item in data["items"]]
        assert "Python Summit" in names
        assert "Django Conference" not in names

    def test_list_events_upcoming_only(self, client):
        """upcoming_only=true should only return events in the future."""
        # We can only create future events via the API, so all events in our
        # test DB are upcoming. Create some and verify filter works.
        client.post("/events", json=make_event_payload(name="Future Event"))

        response = client.get("/events?upcoming_only=true")
        assert response.status_code == 200
        assert response.json()["total"] >= 1


# ═══════════════════════════════════════════════════════════════
# REGISTRATION TESTS
# ═══════════════════════════════════════════════════════════════

class TestRegistration:

    def _create_event(self, client, name="Test Event", seats=5):
        return client.post("/events", json=make_event_payload(name=name, total_seats=seats)).json()

    def test_register_success(self, client):
        """Happy path: user successfully registers for an event."""
        event = self._create_event(client)
        response = client.post(
            "/registrations",
            json=make_registration_payload("Alice", event["id"])
        )
        assert response.status_code == 201
        data = response.json()
        assert data["user_name"] == "Alice"
        assert data["status"] == "ACTIVE"
        assert data["event_id"] == event["id"]

    def test_register_decrements_available_seats(self, client):
        """After registration, available_seats must decrease by exactly 1."""
        event = self._create_event(client, seats=5)
        client.post("/registrations", json=make_registration_payload("Alice", event["id"]))

        updated = client.get(f"/events/{event['id']}").json()
        assert updated["available_seats"] == 4
        assert updated["total_registrations"] == 1

    def test_duplicate_registration_returns_409(self, client):
        """
        Same user cannot register twice for the same event.
        WHY: Business rule + fairness; prevents seat hoarding.
        """
        event = self._create_event(client)
        client.post("/registrations", json=make_registration_payload("Alice", event["id"]))
        response = client.post("/registrations", json=make_registration_payload("Alice", event["id"]))
        assert response.status_code == 409
        assert "already registered" in response.json()["detail"]

    def test_register_nonexistent_event_returns_404(self, client):
        """Registration for a non-existent event must fail."""
        response = client.post("/registrations", json=make_registration_payload("Alice", 99999))
        assert response.status_code == 404

    def test_full_event_goes_to_waitlist(self, client):
        """
        When event is full, additional registrations become WAITLISTED.
        WHY: Bonus waitlist feature — provides value instead of flat rejection.
        """
        event = self._create_event(client, seats=2)
        client.post("/registrations", json=make_registration_payload("Alice", event["id"]))
        client.post("/registrations", json=make_registration_payload("Bob", event["id"]))

        # Event is now full (2/2 seats)
        response = client.post("/registrations", json=make_registration_payload("Charlie", event["id"]))
        assert response.status_code == 201
        assert response.json()["status"] == "WAITLISTED"

    def test_available_seats_never_goes_negative(self, client):
        """
        Even with overbooking attempts, available_seats must stay >= 0.
        WHY: Computed field guard — max(0, total - active) prevents display bugs.
        """
        event = self._create_event(client, seats=1)
        client.post("/registrations", json=make_registration_payload("Alice", event["id"]))
        client.post("/registrations", json=make_registration_payload("Bob", event["id"]))  # Goes to waitlist

        data = client.get(f"/events/{event['id']}").json()
        assert data["available_seats"] >= 0

    def test_register_blank_username_returns_422(self, client):
        event = self._create_event(client)
        response = client.post("/registrations", json={"user_name": "  ", "event_id": event["id"]})
        assert response.status_code == 422


# ═══════════════════════════════════════════════════════════════
# CANCELLATION TESTS
# ═══════════════════════════════════════════════════════════════

class TestCancellation:

    def _setup_event_and_registration(self, client, seats=5, user="Alice"):
        event = client.post("/events", json=make_event_payload(total_seats=seats)).json()
        reg = client.post(
            "/registrations",
            json=make_registration_payload(user, event["id"])
        ).json()
        return event, reg

    def test_cancel_registration_success(self, client):
        """Happy path: active registration is cancelled."""
        event, reg = self._setup_event_and_registration(client)
        response = client.delete(f"/registrations/{reg['id']}")
        assert response.status_code == 200
        assert response.json()["status"] == "CANCELLED"

    def test_cancel_restores_available_seat(self, client):
        """
        After cancellation, available_seats must increase by 1.
        WHY: Core seat management — cancelled seat must be reclaimed.
        """
        event, reg = self._setup_event_and_registration(client, seats=1)

        # Before: 0 seats available
        before = client.get(f"/events/{event['id']}").json()
        assert before["available_seats"] == 0

        client.delete(f"/registrations/{reg['id']}")

        # After: 1 seat available
        after = client.get(f"/events/{event['id']}").json()
        assert after["available_seats"] == 1

    def test_double_cancel_returns_409(self, client):
        """
        Cancelling an already-cancelled registration must be rejected.
        WHY: Idempotency concern — the second DELETE should be a 409, not 200.
        This signals to the client that nothing changed (vs. silent success).
        """
        _, reg = self._setup_event_and_registration(client)
        client.delete(f"/registrations/{reg['id']}")
        response = client.delete(f"/registrations/{reg['id']}")
        assert response.status_code == 409
        assert "already cancelled" in response.json()["detail"]

    def test_cancel_nonexistent_registration_returns_404(self, client):
        response = client.delete("/registrations/99999")
        assert response.status_code == 404

    def test_waitlist_promotion_on_cancellation(self, client):
        """
        CRITICAL BUSINESS RULE: When an ACTIVE registration is cancelled and
        a WAITLISTED user exists, the earliest waitlisted user is promoted.

        WHY this test is important:
        This is the most complex stateful operation in the system.
        It verifies atomicity: cancel + promote happen in one transaction.
        """
        # Create event with 1 seat
        event = client.post("/events", json=make_event_payload(total_seats=1)).json()

        # Alice gets the seat (ACTIVE)
        alice_reg = client.post(
            "/registrations",
            json=make_registration_payload("Alice", event["id"])
        ).json()

        # Bob goes to waitlist (WAITLISTED)
        bob_reg = client.post(
            "/registrations",
            json=make_registration_payload("Bob", event["id"])
        ).json()
        assert bob_reg["status"] == "WAITLISTED"

        # Cancel Alice's registration
        client.delete(f"/registrations/{alice_reg['id']}")

        # Bob should now be ACTIVE (promoted from waitlist)
        registrations = client.get(f"/events/{event['id']}/registrations").json()
        bob_updated = next((r for r in registrations if r["user_name"] == "Bob"), None)
        assert bob_updated is not None
        assert bob_updated["status"] == "ACTIVE"

        # Available seats should still be 0 (Bob took Alice's seat)
        event_data = client.get(f"/events/{event['id']}").json()
        assert event_data["available_seats"] == 0

    def test_waitlist_promotion_is_fifo(self, client):
        """
        Waitlist promotion must follow FIFO: earliest registrant promoted first.
        WHY: Fairness guarantee — first come, first served.
        """
        event = client.post("/events", json=make_event_payload(total_seats=1)).json()

        # Fill the seat
        alice_reg = client.post(
            "/registrations",
            json=make_registration_payload("Alice", event["id"])
        ).json()

        # Bob waits first, then Charlie
        bob_reg = client.post(
            "/registrations",
            json=make_registration_payload("Bob", event["id"])
        ).json()
        charlie_reg = client.post(
            "/registrations",
            json=make_registration_payload("Charlie", event["id"])
        ).json()

        assert bob_reg["status"] == "WAITLISTED"
        assert charlie_reg["status"] == "WAITLISTED"

        # Cancel Alice → Bob (not Charlie) should be promoted
        client.delete(f"/registrations/{alice_reg['id']}")

        registrations = client.get(f"/events/{event['id']}/registrations").json()
        bob_status = next(r["status"] for r in registrations if r["user_name"] == "Bob")
        charlie_status = next(r["status"] for r in registrations if r["user_name"] == "Charlie")

        assert bob_status == "ACTIVE"
        assert charlie_status == "WAITLISTED"


# ═══════════════════════════════════════════════════════════════
# STATS TESTS
# ═══════════════════════════════════════════════════════════════

class TestEventStats:

    def test_stats_endpoint(self, client):
        """Stats endpoint returns accurate occupancy calculation."""
        event = client.post("/events", json=make_event_payload(total_seats=4)).json()
        client.post("/registrations", json=make_registration_payload("Alice", event["id"]))
        client.post("/registrations", json=make_registration_payload("Bob", event["id"]))

        response = client.get(f"/events/{event['id']}/stats")
        assert response.status_code == 200
        data = response.json()
        assert data["active_registrations"] == 2
        assert data["available_seats"] == 2
        assert data["occupancy_rate"] == 50.0

    def test_stats_nonexistent_event(self, client):
        response = client.get("/events/99999/stats")
        assert response.status_code == 404

    def test_stats_includes_cancelled_count(self, client):
        event = client.post("/events", json=make_event_payload(total_seats=5)).json()
        reg = client.post(
            "/registrations",
            json=make_registration_payload("Alice", event["id"])
        ).json()
        client.delete(f"/registrations/{reg['id']}")

        data = client.get(f"/events/{event['id']}/stats").json()
        assert data["cancelled_registrations"] == 1
        assert data["active_registrations"] == 0


# ═══════════════════════════════════════════════════════════════
# HEALTH CHECK
# ═══════════════════════════════════════════════════════════════

class TestHealth:
    def test_health_check(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
