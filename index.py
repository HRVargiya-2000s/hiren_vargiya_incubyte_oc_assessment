import os
from pathlib import Path

project_root = Path(__file__).resolve().parent
os.environ.setdefault("DATABASE", "/tmp/evently.sqlite3")
os.environ.setdefault("FRONTEND_DIST", str(project_root / "public"))

from app import create_app

app = create_app()
