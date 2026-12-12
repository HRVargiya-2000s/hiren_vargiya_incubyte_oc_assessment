import os

os.environ.setdefault("DATABASE", "/tmp/evently.sqlite3")

from app import create_app

app = create_app()
