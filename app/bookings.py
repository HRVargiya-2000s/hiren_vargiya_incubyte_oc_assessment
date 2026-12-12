from datetime import datetime, timezone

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


@bookings_bp.post("/<int:booking_id>/cancel")
@token_required
def cancel_booking(booking_id):
    db = get_db()
    db.execute("BEGIN IMMEDIATE")
    booking = db.execute(
        """SELECT b.id, b.user_id, b.event_id, b.tickets, b.status, e.starts_at
           FROM bookings b JOIN events e ON e.id = b.event_id WHERE b.id = ?""",
        (booking_id,),
    ).fetchone()
    if booking is None:
        db.rollback()
        return jsonify(error="Booking not found"), 404
    if booking["user_id"] != g.current_user["id"]:
        db.rollback()
        return jsonify(error="You can only cancel your own bookings"), 403
    if booking["status"] == "cancelled":
        db.rollback()
        return jsonify(error="Booking has already been cancelled"), 409
    now = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    if booking["starts_at"] <= now:
        db.rollback()
        return jsonify(error="Event has already started"), 409

    db.execute("UPDATE bookings SET status = 'cancelled' WHERE id = ?", (booking_id,))
    db.execute(
        "UPDATE events SET seats_available = seats_available + ? WHERE id = ?",
        (booking["tickets"], booking["event_id"]),
    )
    db.commit()
    return jsonify(id=booking_id, status="cancelled")
