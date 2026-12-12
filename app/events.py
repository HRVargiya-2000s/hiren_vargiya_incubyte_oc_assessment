from datetime import datetime, timezone

from flask import Blueprint, jsonify, request

from .auth import token_required
from .db import get_db


events_bp = Blueprint("events", __name__)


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
                if price < 0:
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
