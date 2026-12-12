import re
import sqlite3
from functools import wraps

from flask import Blueprint, current_app, g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from .db import get_db
from .tokens import InvalidToken, create_token, read_token


auth_bp = Blueprint("auth", __name__)


def _json_object():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None
    return data


def token_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        authorization = request.headers.get("Authorization", "")
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not token:
            return jsonify(error="Authentication required"), 401
        try:
            claims = read_token(token, current_app.config["JWT_SECRET"])
        except InvalidToken:
            return jsonify(error="Invalid or expired token"), 401
        user = get_db().execute(
            "SELECT id, name, email, role FROM users WHERE id = ?", (claims["sub"],)
        ).fetchone()
        if user is None:
            return jsonify(error="Invalid or expired token"), 401
        g.current_user = user
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.current_user["role"] != "admin":
            return jsonify(error="Admin access required"), 403
        return view(*args, **kwargs)

    return wrapped


@auth_bp.post("/register")
def register():
    data = _json_object()
    if data is None:
        return jsonify(error="Request body must be a JSON object"), 400
    name = data.get("name", "").strip() if isinstance(data.get("name", ""), str) else ""
    email = data.get("email", "").strip().lower() if isinstance(data.get("email", ""), str) else ""
    password = data.get("password", "")
    if not name or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email) or not isinstance(password, str) or len(password) < 8:
        return jsonify(error="Name, a valid email, and a password of at least 8 characters are required"), 400

    try:
        cursor = get_db().execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (name, email, generate_password_hash(password)),
        )
        get_db().commit()
    except sqlite3.IntegrityError:
        return jsonify(error="Email is already registered"), 409

    user = {"id": cursor.lastrowid, "name": name, "email": email, "role": "user"}
    return jsonify(access_token=_token_for(user), token_type="Bearer", user=user), 201


@auth_bp.post("/login")
def login():
    data = _json_object()
    if data is None:
        return jsonify(error="Request body must be a JSON object"), 400
    email = data.get("email", "").strip().lower() if isinstance(data.get("email", ""), str) else ""
    password = data.get("password", "")
    user = get_db().execute(
        "SELECT id, name, email, role, password_hash FROM users WHERE email = ?", (email,)
    ).fetchone()
    if user is None or not isinstance(password, str) or not check_password_hash(user["password_hash"], password):
        return jsonify(error="Invalid email or password"), 401

    public_user = {key: user[key] for key in ("id", "name", "email", "role")}
    return jsonify(access_token=_token_for(public_user), token_type="Bearer", user=public_user)


def _token_for(user):
    return create_token(
        user["id"], user["role"], current_app.config["JWT_SECRET"], current_app.config["JWT_TTL_SECONDS"]
    )
