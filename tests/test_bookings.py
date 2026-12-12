from datetime import datetime, timedelta, timezone

from app.db import get_db
from werkzeug.security import generate_password_hash


def login_as_admin(app, client):
    with app.app_context():
        get_db().execute(
            "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, 'admin')",
            ("Admin", "admin@example.com", generate_password_hash("long-enough-pass")),
        )
        get_db().commit()
    response = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "long-enough-pass"},
    )
    return {"Authorization": f"Bearer {response.json['access_token']}"}


def create_event(client, admin_headers, code="EVT-300", starts_at=None):
    starts_at = starts_at or (datetime.now(timezone.utc) + timedelta(days=15)).isoformat().replace("+00:00", "Z")
    response = client.post(
        "/api/events",
        json={
            "event_code": code,
            "name": "Evening Set",
            "venue": "Town Hall",
            "category": "concert",
            "starts_at": starts_at,
            "ticket_price": 25,
            "seats_available": 10,
        },
        headers=admin_headers,
    )
    return response.json


def register_user(client, email):
    response = client.post(
        "/api/auth/register",
        json={"name": "Ticket Holder", "email": email, "password": "long-enough-pass"},
    )
    return {"Authorization": f"Bearer {response.json['access_token']}"}


def make_booking(client, event, user_headers, tickets=2):
    return client.post(
        f"/api/events/{event['id']}/book",
        json={"tickets": tickets},
        headers=user_headers,
    ).json


def test_owner_can_cancel_once_and_restore_the_seats(app, client):
    admin = login_as_admin(app, client)
    event = create_event(client, admin)
    user = register_user(client, "one@example.com")
    booking = make_booking(client, event, user)

    cancelled = client.post(f"/api/bookings/{booking['id']}/cancel", headers=user)
    twice = client.post(f"/api/bookings/{booking['id']}/cancel", headers=user)

    assert cancelled.status_code == 200
    assert cancelled.json["status"] == "cancelled"
    assert twice.status_code == 409
    with app.app_context():
        seats = get_db().execute("SELECT seats_available FROM events WHERE id = ?", (event["id"],)).fetchone()[0]
        status = get_db().execute("SELECT status FROM bookings WHERE id = ?", (booking["id"],)).fetchone()[0]
        assert seats == 10
        assert status == "cancelled"


def test_only_the_booking_owner_can_cancel(app, client):
    admin = login_as_admin(app, client)
    event = create_event(client, admin)
    owner = register_user(client, "owner@example.com")
    another_user = register_user(client, "another@example.com")
    booking = make_booking(client, event, owner)

    response = client.post(f"/api/bookings/{booking['id']}/cancel", headers=another_user)

    assert response.status_code == 403
    with app.app_context():
        seats = get_db().execute("SELECT seats_available FROM events WHERE id = ?", (event["id"],)).fetchone()[0]
        assert seats == 8


def test_booking_cannot_be_cancelled_after_the_event_starts(app, client):
    admin = login_as_admin(app, client)
    event = create_event(client, admin)
    user = register_user(client, "late@example.com")
    booking = make_booking(client, event, user)
    started = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat().replace("+00:00", "Z")
    update = {
        "event_code": event["event_code"], "name": event["name"], "venue": event["venue"],
        "category": event["category"], "starts_at": started, "ticket_price": event["ticket_price"],
        "seats_available": 8,
    }
    client.put(f"/api/events/{event['id']}", json=update, headers=admin)

    response = client.post(f"/api/bookings/{booking['id']}/cancel", headers=user)

    assert response.status_code == 409
    assert response.json["error"] == "Event has already started"
