from flask import Blueprint, g, jsonify

from .auth import token_required
from .db import get_db


bookings_bp = Blueprint("bookings", __name__)


@bookings_bp.get("/me")
@token_required
def my_bookings():
    rows = get_db().execute(
        """SELECT b.id, b.event_id, b.tickets, b.unit_price, b.total_price,
                  b.booked_at, b.status, e.event_code, e.name, e.venue,
                  e.category, e.starts_at
           FROM bookings b JOIN events e ON e.id = b.event_id
           WHERE b.user_id = ? ORDER BY b.booked_at DESC, b.id DESC""",
        (g.current_user["id"],),
    ).fetchall()
    return jsonify([dict(row) for row in rows])
