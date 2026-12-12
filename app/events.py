import math
import sqlite3
import uuid
from datetime import date, datetime, timedelta, timezone

from flask import Blueprint, g, jsonify, request

from .auth import admin_required, token_required
from .db import get_db


events_bp = Blueprint("events", __name__)


def _event_values(data):
    if not isinstance(data, dict):
        raise ValueError("Event details must be an object")
    text_fields = ("event_code", "name", "venue", "category", "starts_at")
    values = {}
    for field in text_fields:
        value = data.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} is required")
        values[field] = value.strip()
    try:
        starts_at = datetime.fromisoformat(values["starts_at"].replace("Z", "+00:00"))
    except ValueError as error:
        raise ValueError("starts_at must be an ISO date-time") from error
    if starts_at.tzinfo is None:
        starts_at = starts_at.replace(tzinfo=timezone.utc)
    values["starts_at"] = starts_at.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")

    price = data.get("ticket_price")
    seats = data.get("seats_available")
    if isinstance(price, bool) or not isinstance(price, (int, float)) or not math.isfinite(price) or price < 0:
        raise ValueError("ticket_price must be a finite non-negative number")
    if isinstance(seats, bool) or not isinstance(seats, int) or seats < 0:
        raise ValueError("seats_available must be a non-negative whole number")
    values["ticket_price"] = price
    values["seats_available"] = seats
    return values


@events_bp.post("")
@token_required
@admin_required
def create_event():
    try:
        values = _event_values(request.get_json(silent=True))
    except ValueError as error:
        return jsonify(error=str(error)), 400
    event_id = str(uuid.uuid4())
    try:
        get_db().execute(
            """INSERT INTO events
               (id, event_code, name, venue, category, starts_at, ticket_price, seats_available)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (event_id, values["event_code"], values["name"], values["venue"], values["category"],
             values["starts_at"], values["ticket_price"], values["seats_available"]),
        )
        get_db().commit()
    except sqlite3.IntegrityError:
        get_db().rollback()
        return jsonify(error="Event code is already in use"), 409
    return jsonify({"id": event_id, **values}), 201


@events_bp.put("/<event_id>")
@token_required
@admin_required
def update_event(event_id):
    try:
        values = _event_values(request.get_json(silent=True))
    except ValueError as error:
        return jsonify(error=str(error)), 400
    try:
        cursor = get_db().execute(
            """UPDATE events SET event_code = ?, name = ?, venue = ?, category = ?,
                      starts_at = ?, ticket_price = ?, seats_available = ? WHERE id = ?""",
            (values["event_code"], values["name"], values["venue"], values["category"],
             values["starts_at"], values["ticket_price"], values["seats_available"], event_id),
        )
    except sqlite3.IntegrityError:
        get_db().rollback()
        return jsonify(error="Event code is already in use"), 409
    if cursor.rowcount == 0:
        get_db().rollback()
        return jsonify(error="Event not found"), 404
    try:
        get_db().commit()
    except sqlite3.IntegrityError:
        get_db().rollback()
        return jsonify(error="Event code is already in use"), 409
    return jsonify({"id": event_id, **values})


@events_bp.delete("/<event_id>")
@token_required
@admin_required
def delete_event(event_id):
    try:
        cursor = get_db().execute("DELETE FROM events WHERE id = ?", (event_id,))
    except sqlite3.IntegrityError:
        get_db().rollback()
        return jsonify(error="Event has bookings and cannot be deleted"), 409
    if cursor.rowcount == 0:
        get_db().rollback()
        return jsonify(error="Event not found"), 404
    try:
        get_db().commit()
    except sqlite3.IntegrityError:
        get_db().rollback()
        return jsonify(error="Event has bookings and cannot be deleted"), 409
    return "", 204


@events_bp.post("/<event_id>/add-seats")
@token_required
@admin_required
def add_seats(event_id):
    data = request.get_json(silent=True)
    seats = data.get("seats") if isinstance(data, dict) else None
    if isinstance(seats, bool) or not isinstance(seats, int) or seats < 1:
        return jsonify(error="seats must be a positive whole number"), 400
    cursor = get_db().execute(
        "UPDATE events SET seats_available = seats_available + ? WHERE id = ?",
        (seats, event_id),
    )
    if cursor.rowcount == 0:
        get_db().rollback()
        return jsonify(error="Event not found"), 404
    get_db().commit()
    event = get_db().execute(
        "SELECT id, event_code, name, venue, category, starts_at, ticket_price, seats_available FROM events WHERE id = ?",
        (event_id,),
    ).fetchone()
    return jsonify(dict(event))


@events_bp.post("/<event_id>/book")
@token_required
def book_event(event_id):
    data = request.get_json(silent=True)
    tickets = data.get("tickets") if isinstance(data, dict) else None
    if isinstance(tickets, bool) or not isinstance(tickets, int) or tickets < 1:
        return jsonify(error="tickets must be a positive whole number"), 400

    db = get_db()
    db.execute("BEGIN IMMEDIATE")
    event = db.execute(
        "SELECT id, starts_at, ticket_price, seats_available FROM events WHERE id = ?", (event_id,)
    ).fetchone()
    if event is None:
        db.rollback()
        return jsonify(error="Event not found"), 404
    now = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    if event["starts_at"] <= now:
        db.rollback()
        return jsonify(error="Event has already started"), 409
    if event["seats_available"] < tickets:
        db.rollback()
        return jsonify(error="Not enough seats available"), 409

    price = event["ticket_price"]
    total = round(price * tickets, 2)
    cursor = db.execute(
        """INSERT INTO bookings (user_id, event_id, tickets, unit_price, total_price)
           VALUES (?, ?, ?, ?, ?)""",
        (g.current_user["id"], event_id, tickets, price, total),
    )
    db.execute("UPDATE events SET seats_available = seats_available - ? WHERE id = ?", (tickets, event_id))
    db.commit()
    return jsonify(
        id=cursor.lastrowid, event_id=event_id, tickets=tickets, unit_price=price,
        total_price=total, status="confirmed",
    ), 201


@events_bp.get("")
@token_required
def list_events():
    return jsonify(_upcoming_events())


@events_bp.get("/search")
@token_required
def search_events():
    filters = request.args
    clauses = []
    values = []

    for field in ("name", "venue", "category"):
        value = filters.get(field, "").strip()
        if value:
            clauses.append(f"lower({field}) LIKE lower(?)")
            values.append(f"%{value}%")
    query = filters.get("q", "").strip()
    if query:
        clauses.append("(lower(name) LIKE lower(?) OR lower(venue) LIKE lower(?) OR lower(category) LIKE lower(?))")
        values.extend([f"%{query}%"] * 3)

    for key, operator in (("from_date", ">="), ("to_date", "<=")):
        value = filters.get(key, "").strip()
        if value:
            try:
                if key == "to_date" and len(value) == 10:
                    next_day = date.fromisoformat(value) + timedelta(days=1)
                    parsed = datetime.combine(next_day, datetime.min.time(), timezone.utc)
                    operator = "<"
                else:
                    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
                    if parsed.tzinfo is None:
                        parsed = parsed.replace(tzinfo=timezone.utc)
            except ValueError:
                return jsonify(error=f"{key} must be an ISO date or date-time"), 400
            clauses.append(f"starts_at {operator} ?")
            values.append(parsed.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"))

    for key, operator in (("min_price", ">="), ("max_price", "<=")):
        value = filters.get(key, "").strip()
        if value:
            try:
                price = float(value)
                if not math.isfinite(price) or price < 0:
                    raise ValueError
            except ValueError:
                return jsonify(error=f"{key} must be a non-negative number"), 400
            clauses.append(f"ticket_price {operator} ?")
            values.append(price)

    return jsonify(_upcoming_events(clauses, values))


def _upcoming_events(filters=None, values=None):
    now = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    clauses = ["starts_at > ?", *(filters or [])]
    parameters = [now, *(values or [])]
    where = " AND ".join(clauses)
    rows = get_db().execute(
        f"""SELECT id, event_code, name, venue, category, starts_at,
                   ticket_price, seats_available
            FROM events WHERE {where} ORDER BY starts_at""",
        parameters,
    ).fetchall()
    return [dict(row) for row in rows]
