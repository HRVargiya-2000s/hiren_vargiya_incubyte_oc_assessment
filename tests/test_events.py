from datetime import datetime, timedelta, timezone

from app.db import get_db
from werkzeug.security import generate_password_hash


def user_token(client):
    response = client.post(
        "/api/auth/register",
        json={"name": "Ada Lovelace", "email": "ada@example.com", "password": "long-enough-pass"},
    )
    return response.json["access_token"]


def admin_token(app, client):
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
    return response.json["access_token"]


def event_body(code="EVT-100"):
    starts_at = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat().replace("+00:00", "Z")
    return {
        "event_code": code,
        "name": "Autumn Sessions",
        "venue": "Town Hall",
        "category": "concert",
        "starts_at": starts_at,
        "ticket_price": 35,
        "seats_available": 80,
    }


def insert_event(app, code, name, category, price, starts_at):
    with app.app_context():
        get_db().execute(
            """INSERT INTO events
               (id, event_code, name, venue, category, starts_at, ticket_price, seats_available)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (code, code, name, "Town Hall", category, starts_at, price, 12),
        )
        get_db().commit()


def test_event_list_requires_a_bearer_token(client):
    response = client.get("/api/events")

    assert response.status_code == 401
    assert response.json["error"] == "Authentication required"


def test_event_list_returns_an_empty_list_when_no_upcoming_events_exist(client):
    token = user_token(client)

    response = client.get("/api/events", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    assert response.json == []


def test_event_search_filters_by_category_and_maximum_price(app, client):
    future = (datetime.now(timezone.utc) + timedelta(days=10)).isoformat().replace("+00:00", "Z")
    insert_event(app, "EVT-1", "Summer Sounds", "concert", 40, future)
    insert_event(app, "EVT-2", "Design Forum", "conference", 30, future)
    insert_event(app, "EVT-3", "Arena Night", "concert", 80, future)
    token = user_token(client)

    response = client.get(
        "/api/events/search?category=concert&max_price=50",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert [event["event_code"] for event in response.json] == ["EVT-1"]


def test_event_search_includes_the_entire_end_date(app, client):
    event_date = (datetime.now(timezone.utc) + timedelta(days=4)).date()
    evening = datetime.combine(event_date, datetime.min.time(), timezone.utc).replace(hour=20).isoformat().replace("+00:00", "Z")
    insert_event(app, "EVT-END-OF-DAY", "Late Set", "concert", 20, evening)
    token = user_token(client)

    response = client.get(
        f"/api/events/search?from_date={event_date.isoformat()}&to_date={event_date.isoformat()}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert [event["event_code"] for event in response.json] == ["EVT-END-OF-DAY"]


def test_regular_user_cannot_create_an_event(client):
    token = user_token(client)

    response = client.post(
        "/api/events",
        json=event_body(),
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403
    assert response.json["error"] == "Admin access required"


def test_admin_can_create_an_event_but_event_code_must_be_unique(app, client):
    token = admin_token(app, client)
    headers = {"Authorization": f"Bearer {token}"}

    first = client.post("/api/events", json=event_body(), headers=headers)
    duplicate = client.post("/api/events", json=event_body(), headers=headers)

    assert first.status_code == 201
    assert first.json["event_code"] == "EVT-100"
    assert duplicate.status_code == 409
    assert duplicate.json["error"] == "Event code is already in use"


def test_event_price_must_be_finite(app, client):
    admin = admin_token(app, client)
    body = event_body()
    body["ticket_price"] = float("inf")

    response = client.post("/api/events", json=body, headers={"Authorization": f"Bearer {admin}"})

    assert response.status_code == 400
    assert response.json["error"] == "ticket_price must be a finite non-negative number"


def test_admin_can_update_an_event(app, client):
    token = admin_token(app, client)
    headers = {"Authorization": f"Bearer {token}"}
    created = client.post("/api/events", json=event_body(), headers=headers)
    updated_body = event_body("EVT-101")
    updated_body["name"] = "Autumn Sessions: Late Show"

    response = client.put(f"/api/events/{created.json['id']}", json=updated_body, headers=headers)

    assert response.status_code == 200
    assert response.json["event_code"] == "EVT-101"
    assert response.json["name"] == "Autumn Sessions: Late Show"


def test_admin_cannot_update_an_event_to_a_duplicate_code(app, client):
    token = admin_token(app, client)
    headers = {"Authorization": f"Bearer {token}"}
    first = client.post("/api/events", json=event_body("EVT-201"), headers=headers)
    client.post("/api/events", json=event_body("EVT-202"), headers=headers)

    response = client.put(
        f"/api/events/{first.json['id']}",
        json=event_body("EVT-202"),
        headers=headers,
    )

    assert response.status_code == 409
    assert response.json["error"] == "Event code is already in use"


def test_admin_can_delete_an_event(app, client):
    token = admin_token(app, client)
    headers = {"Authorization": f"Bearer {token}"}
    created = client.post("/api/events", json=event_body(), headers=headers)

    response = client.delete(f"/api/events/{created.json['id']}", headers=headers)

    assert response.status_code == 204
    with app.app_context():
        assert get_db().execute("SELECT id FROM events WHERE id = ?", (created.json["id"],)).fetchone() is None


def test_admin_can_add_seats_to_an_event(app, client):
    token = admin_token(app, client)
    headers = {"Authorization": f"Bearer {token}"}
    created = client.post("/api/events", json=event_body(), headers=headers)

    response = client.post(
        f"/api/events/{created.json['id']}/add-seats",
        json={"seats": 20},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json["seats_available"] == 100


def test_regular_user_cannot_add_seats(app, client):
    admin = admin_token(app, client)
    created = client.post("/api/events", json=event_body(), headers={"Authorization": f"Bearer {admin}"})
    user = user_token(client)

    response = client.post(
        f"/api/events/{created.json['id']}/add-seats",
        json={"seats": 5},
        headers={"Authorization": f"Bearer {user}"},
    )

    assert response.status_code == 403


def test_admin_cannot_add_a_non_positive_number_of_seats(app, client):
    admin = admin_token(app, client)
    headers = {"Authorization": f"Bearer {admin}"}
    created = client.post("/api/events", json=event_body(), headers=headers)

    response = client.post(
        f"/api/events/{created.json['id']}/add-seats",
        json={"seats": 0},
        headers=headers,
    )

    assert response.status_code == 400
    assert response.json["error"] == "seats must be a positive whole number"
    assert created.json["seats_available"] == 80


def test_booking_reserves_seats_and_keeps_the_price_at_booking_time(app, client):
    admin = admin_token(app, client)
    created = client.post("/api/events", json=event_body(), headers={"Authorization": f"Bearer {admin}"})
    user = user_token(client)
    user_headers = {"Authorization": f"Bearer {user}"}

    response = client.post(
        f"/api/events/{created.json['id']}/book",
        json={"tickets": 2},
        headers=user_headers,
    )
    with app.app_context():
        seats_after_booking = get_db().execute(
            "SELECT seats_available FROM events WHERE id = ?", (created.json["id"],)
        ).fetchone()[0]
    updated = event_body()
    updated["ticket_price"] = 99
    updated["seats_available"] = seats_after_booking
    client.put(f"/api/events/{created.json['id']}", json=updated, headers={"Authorization": f"Bearer {admin}"})
    bookings = client.get("/api/bookings/me", headers=user_headers)

    assert response.status_code == 201
    assert response.json["tickets"] == 2
    assert response.json["total_price"] == 70
    assert response.json["status"] == "confirmed"
    assert bookings.status_code == 200
    assert bookings.json[0]["total_price"] == 70
    with app.app_context():
        seats = get_db().execute("SELECT seats_available FROM events WHERE id = ?", (created.json["id"],)).fetchone()[0]
        assert seats == seats_after_booking == 78


def test_invalid_and_oversized_bookings_do_not_change_inventory(app, client):
    admin = admin_token(app, client)
    created = client.post("/api/events", json=event_body(), headers={"Authorization": f"Bearer {admin}"})
    user = user_token(client)
    headers = {"Authorization": f"Bearer {user}"}

    invalid = client.post(f"/api/events/{created.json['id']}/book", json={"tickets": 0}, headers=headers)
    too_many = client.post(f"/api/events/{created.json['id']}/book", json={"tickets": 81}, headers=headers)

    assert invalid.status_code == 400
    assert too_many.status_code == 409
    with app.app_context():
        seats = get_db().execute("SELECT seats_available FROM events WHERE id = ?", (created.json["id"],)).fetchone()[0]
        assert seats == 80


def test_past_event_cannot_be_booked(app, client):
    past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat().replace("+00:00", "Z")
    insert_event(app, "PAST-1", "Old Show", "concert", 20, past)
    user = user_token(client)

    response = client.post(
        "/api/events/PAST-1/book",
        json={"tickets": 1},
        headers={"Authorization": f"Bearer {user}"},
    )

    assert response.status_code == 409
    assert response.json["error"] == "Event has already started"
