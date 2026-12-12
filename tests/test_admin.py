from datetime import datetime, timedelta, timezone

from app.db import get_db
from werkzeug.security import generate_password_hash


def login_admin(app, client):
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


def register_user(client, email):
    response = client.post(
        "/api/auth/register",
        json={"name": "Ticket Holder", "email": email, "password": "long-enough-pass"},
    )
    return {"Authorization": f"Bearer {response.json['access_token']}"}


def create_event(client, admin):
    starts_at = (datetime.now(timezone.utc) + timedelta(days=8)).isoformat().replace("+00:00", "Z")
    response = client.post(
        "/api/events",
        json={
            "event_code": "REPORT-001", "name": "Metric Night", "venue": "Town Hall",
            "category": "concert", "starts_at": starts_at, "ticket_price": 35,
            "seats_available": 20,
        },
        headers=admin,
    )
    return response.json


def book(client, event, user, tickets):
    return client.post(
        f"/api/events/{event['id']}/book",
        json={"tickets": tickets},
        headers=user,
    ).json


def test_admin_summary_reports_confirmed_and_cancelled_sales(app, client):
    admin = login_admin(app, client)
    event = create_event(client, admin)
    first_user = register_user(client, "first@example.com")
    second_user = register_user(client, "second@example.com")
    cancelled_booking = book(client, event, first_user, 2)
    book(client, event, second_user, 1)
    client.post(f"/api/bookings/{cancelled_booking['id']}/cancel", headers=first_user)

    response = client.get("/api/admin/summary", headers=admin)

    assert response.status_code == 200
    assert response.json["upcoming_events"] == 1
    assert response.json["confirmed_bookings"] == 1
    assert response.json["cancelled_bookings"] == 1
    assert response.json["tickets_sold"] == 1
    assert response.json["gross_revenue"] == 35
    assert response.json["event_sales"][0]["event_code"] == "REPORT-001"
    assert response.json["event_sales"][0]["tickets_sold"] == 1


def test_admin_summary_is_not_available_to_regular_users(client):
    user = register_user(client, "viewer@example.com")

    response = client.get("/api/admin/summary", headers=user)

    assert response.status_code == 403
    assert response.json["error"] == "Admin access required"
