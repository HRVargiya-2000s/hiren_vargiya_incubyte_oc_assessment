import base64
import hashlib
import hmac
import json
import time

from app import create_app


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


def test_admin_can_be_bootstrapped_from_app_configuration(tmp_path):
    application = create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "admin.sqlite3"),
        "JWT_SECRET": "test-secret",
        "ADMIN_NAME": "Event Admin",
        "ADMIN_EMAIL": "admin@example.com",
        "ADMIN_PASSWORD": "admin-pass-123",
    })

    response = application.test_client().post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "admin-pass-123"},
    )

    assert response.status_code == 200
    assert response.json["user"]["role"] == "admin"


def test_jwt_header_must_use_hs256(client):
    user = register(client).json["user"]
    header = base64.urlsafe_b64encode(b'{"alg":"none","typ":"JWT"}').rstrip(b"=").decode()
    payload = base64.urlsafe_b64encode(
        json.dumps({"alg": "HS256", "sub": user["id"], "exp": int(time.time()) + 60}).encode()
    ).rstrip(b"=").decode()
    signing_input = f"{header}.{payload}"
    signature = base64.urlsafe_b64encode(
        hmac.new(b"test-secret", signing_input.encode(), hashlib.sha256).digest()
    ).rstrip(b"=").decode()

    response = client.get(
        "/api/events",
        headers={"Authorization": f"Bearer {signing_input}.{signature}"},
    )

    assert response.status_code == 401


def test_auth_endpoints_reject_non_object_json(client):
    register_response = client.post("/api/auth/register", json=["not", "an", "object"])
    login_response = client.post("/api/auth/login", json=["not", "an", "object"])

    assert register_response.status_code == 400
    assert login_response.status_code == 400


def test_malformed_jwt_json_returns_unauthorized(client):
    header = base64.urlsafe_b64encode(b"[]").rstrip(b"=").decode()
    payload = base64.urlsafe_b64encode(b"{}").rstrip(b"=").decode()

    response = client.get(
        "/api/events",
        headers={"Authorization": f"Bearer {header}.{payload}.invalid"},
    )

    assert response.status_code == 401
