def user_token(client):
    response = client.post(
        "/api/auth/register",
        json={"name": "Ada Lovelace", "email": "ada@example.com", "password": "long-enough-pass"},
    )
    return response.json["access_token"]


def test_event_list_requires_a_bearer_token(client):
    response = client.get("/api/events")

    assert response.status_code == 401
    assert response.json["error"] == "Authentication required"


def test_event_list_returns_an_empty_list_when_no_upcoming_events_exist(client):
    token = user_token(client)

    response = client.get("/api/events", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    assert response.json == []
