def register(client, email="ada@example.com"):
    return client.post(
        "/api/auth/register",
        json={"name": "Ada Lovelace", "email": email, "password": "long-enough-pass"},
    )


def test_registration_creates_a_user_and_returns_a_bearer_token(client):
    response = register(client)

    assert response.status_code == 201
    assert response.json["token_type"] == "Bearer"
    assert response.json["access_token"]
    assert response.json["user"]["email"] == "ada@example.com"
    assert response.json["user"]["role"] == "user"


def test_registration_rejects_a_duplicate_email(client):
    register(client)

    response = register(client)

    assert response.status_code == 409
    assert response.json["error"] == "Email is already registered"


def test_login_returns_a_token_for_valid_credentials(client):
    register(client)

    response = client.post(
        "/api/auth/login",
        json={"email": "ada@example.com", "password": "long-enough-pass"},
    )

    assert response.status_code == 200
    assert response.json["access_token"]


def test_login_rejects_an_incorrect_password(client):
    register(client)

    response = client.post(
        "/api/auth/login",
        json={"email": "ada@example.com", "password": "wrong-password"},
    )

    assert response.status_code == 401
    assert response.json["error"] == "Invalid email or password"
