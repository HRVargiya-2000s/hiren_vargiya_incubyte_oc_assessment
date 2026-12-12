import pytest

from app import create_app


@pytest.fixture
def app(tmp_path):
    application = create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "test.sqlite3"),
        "JWT_SECRET": "test-secret",
        "ADMIN_EMAIL": "",
        "ADMIN_PASSWORD": "",
    })
    yield application


@pytest.fixture
def client(app):
    return app.test_client()
