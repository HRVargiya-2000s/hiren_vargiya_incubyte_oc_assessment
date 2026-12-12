from datetime import datetime, timedelta, timezone

from app.db import get_db


def user_token(client):
    response = client.post(
        "/api/auth/register",
        json={"name": "Ada Lovelace", "email": "ada@example.com", "password": "long-enough-pass"},
    )
    return response.json["access_token"]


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
