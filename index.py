import os

os.environ.setdefault("DATABASE", "/tmp/evently.sqlite3")
os.environ.setdefault("SEED_DEMO_EVENTS", "1")

from app import create_app

app = create_app()
