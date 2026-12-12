from datetime import datetime, timedelta, timezone

from werkzeug.security import generate_password_hash

from .db import get_db


DEMO_EVENTS = (
    ("DEMO-CONCERT", "Indie After Hours", "The Courtyard, Ahmedabad", "concert", 799, 120, 18),
    ("DEMO-CONFERENCE", "Product Makers Meetup", "Riverside Hall, Ahmedabad", "conference", 499, 80, 25),
    ("DEMO-SPORTS", "Sunday Run Club", "Sabarmati Riverfront, Ahmedabad", "sports", 199, 60, 32),
    ("DEMO-THEATRE", "The Last Monsoon", "Natarani Amphitheatre, Ahmedabad", "theatre", 650, 90, 40),
)
DEMO_ATTENDEE_EMAIL = "demo.attendee@example.com"
DEMO_ATTENDEE_PASSWORD = "EventlyDemo123!"
DEMO_ADMIN_EMAIL = "assessment.admin@example.com"
DEMO_ADMIN_PASSWORD = "EventlyAdminDemo123!"


def seed_demo_events(app):
    with app.app_context():
        db = get_db()
        seeded = db.execute(
            "SELECT value FROM app_metadata WHERE key = 'demo_events_seeded'"
        ).fetchone()
        if seeded:
            return

        has_events = db.execute("SELECT 1 FROM events LIMIT 1").fetchone()
        if not has_events:
            now = datetime.now(timezone.utc)
            for code, name, venue, category, price, seats, days_ahead in DEMO_EVENTS:
                starts_at = (now + timedelta(days=days_ahead)).replace(microsecond=0)
                starts_at_text = starts_at.isoformat().replace("+00:00", "Z")
                db.execute(
                    """INSERT INTO events
                       (id, event_code, name, venue, category, starts_at, ticket_price, seats_available)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (f"demo-{code.lower()}", code, name, venue, category, starts_at_text, price, seats),
                )

        db.execute(
            "INSERT INTO app_metadata (key, value) VALUES ('demo_events_seeded', '1')"
        )
        admin_seeded = db.execute(
            "SELECT value FROM app_metadata WHERE key = 'demo_admin_seeded'"
        ).fetchone()
        if not admin_seeded:
            db.execute(
                """INSERT INTO users (name, email, password_hash, role)
                   VALUES (?, ?, ?, 'admin') ON CONFLICT(email) DO NOTHING""",
                ("Assessment Demo Admin", DEMO_ADMIN_EMAIL, generate_password_hash(DEMO_ADMIN_PASSWORD)),
            )
            db.execute(
                "INSERT INTO app_metadata (key, value) VALUES ('demo_admin_seeded', '1')"
            )
        attendee_seeded = db.execute(
            "SELECT value FROM app_metadata WHERE key = 'demo_attendee_seeded'"
        ).fetchone()
        if not attendee_seeded:
            db.execute(
                """INSERT INTO users (name, email, password_hash, role)
                   VALUES (?, ?, ?, 'user') ON CONFLICT(email) DO NOTHING""",
                ("Demo Attendee", DEMO_ATTENDEE_EMAIL, generate_password_hash(DEMO_ATTENDEE_PASSWORD)),
            )
            db.execute(
                "INSERT INTO app_metadata (key, value) VALUES ('demo_attendee_seeded', '1')"
            )
        db.commit()
