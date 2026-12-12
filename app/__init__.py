import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, abort, send_from_directory
from werkzeug.security import generate_password_hash

from .db import init_app as init_database


def create_app(test_config=None):
    load_dotenv()
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE=os.getenv("DATABASE", str(Path(app.instance_path) / "evently.sqlite3")),
        JWT_SECRET=os.getenv("JWT_SECRET", "change-this-development-secret"),
        JWT_TTL_SECONDS=60 * 60 * 24,
        ADMIN_NAME=os.getenv("ADMIN_NAME", "Event Admin"),
        ADMIN_EMAIL=os.getenv("ADMIN_EMAIL"),
        ADMIN_PASSWORD=os.getenv("ADMIN_PASSWORD"),
        SEED_DEMO_EVENTS=os.getenv("SEED_DEMO_EVENTS", "0").strip().lower() in {"1", "true", "yes"},
        FRONTEND_DIST=os.getenv(
            "FRONTEND_DIST",
            str(Path(__file__).resolve().parent.parent / "frontend" / "dist"),
        ),
    )
    if test_config:
        app.config.update(test_config)

    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
    init_database(app)
    if app.config["SEED_DEMO_EVENTS"]:
        from .demo_data import seed_demo_events

        seed_demo_events(app)
    _bootstrap_admin(app)

    from .auth import auth_bp
    from .admin import admin_bp
    from .bookings import bookings_bp
    from .events import events_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")
    app.register_blueprint(events_bp, url_prefix="/api/events")
    app.register_blueprint(bookings_bp, url_prefix="/api/bookings")

    @app.get("/")
    def frontend_index():
        return send_from_directory(app.config["FRONTEND_DIST"], "index.html")

    @app.get("/<path:requested_path>")
    def frontend_routes(requested_path):
        if requested_path == "api" or requested_path.startswith("api/"):
            abort(404)

        frontend_dist = Path(app.config["FRONTEND_DIST"])
        requested_file = frontend_dist / requested_path
        if requested_file.is_file():
            return send_from_directory(frontend_dist, requested_path)
        return send_from_directory(frontend_dist, "index.html")

    return app


def _bootstrap_admin(app):
    email = app.config.get("ADMIN_EMAIL")
    password = app.config.get("ADMIN_PASSWORD")
    if not email and not password:
        return
    if not email or not password or len(password) < 8:
        raise ValueError("Set both ADMIN_EMAIL and an ADMIN_PASSWORD of at least 8 characters")
    with app.app_context():
        from .db import get_db

        get_db().execute(
            """INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, 'admin')
               ON CONFLICT(email) DO UPDATE SET name = excluded.name, role = 'admin'""",
            (app.config["ADMIN_NAME"], email.strip().lower(), generate_password_hash(password)),
        )
        get_db().commit()
