from datetime import datetime, timezone

from werkzeug.security import check_password_hash

from app import create_app
from app.db import get_db


def test_demo_event_seed_is_opt_in(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "empty.sqlite3")})

    with app.app_context():
        count = get_db().execute("SELECT COUNT(*) FROM events").fetchone()[0]

    assert count == 0


def test_demo_event_seed_creates_future_events_without_fake_bookings(tmp_path):
    app = create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "demo.sqlite3"),
        "SEED_DEMO_EVENTS": True,
        "ADMIN_EMAIL": "",
        "ADMIN_PASSWORD": "",
    })

    with app.app_context():
        events = get_db().execute(
            "SELECT event_code, name, starts_at, seats_available FROM events ORDER BY event_code"
        ).fetchall()
        booking_count = get_db().execute("SELECT COUNT(*) FROM bookings").fetchone()[0]
        demo_user = get_db().execute(
            "SELECT email, role, password_hash FROM users WHERE email = ?",
            ("demo.attendee@example.com",),
        ).fetchone()
        demo_admin = get_db().execute(
            "SELECT email, role, password_hash FROM users WHERE email = ?",
            ("assessment.admin@example.com",),
        ).fetchone()

    assert len(events) == 4
    assert all(row[0].startswith("DEMO-") for row in events)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    assert all(row[2] > now for row in events)
    assert all(row[3] > 0 for row in events)
    assert booking_count == 0
    assert demo_user is not None
    assert demo_user[1] == "user"
    assert check_password_hash(demo_user[2], "EventlyDemo123!")
    assert demo_admin is not None
    assert demo_admin[1] == "admin"
    assert check_password_hash(demo_admin[2], "EventlyAdminDemo123!")
