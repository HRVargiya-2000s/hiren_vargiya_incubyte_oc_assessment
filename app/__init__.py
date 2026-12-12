import os
from pathlib import Path

from flask import Flask

from .db import init_app as init_database


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE=os.getenv("DATABASE", str(Path(app.instance_path) / "evently.sqlite3")),
        JWT_SECRET=os.getenv("JWT_SECRET", "change-this-development-secret"),
        JWT_TTL_SECONDS=60 * 60 * 24,
    )
    if test_config:
        app.config.update(test_config)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    init_database(app)

    from .auth import auth_bp
    from .bookings import bookings_bp
    from .events import events_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(events_bp, url_prefix="/api/events")
    app.register_blueprint(bookings_bp, url_prefix="/api/bookings")
    return app
