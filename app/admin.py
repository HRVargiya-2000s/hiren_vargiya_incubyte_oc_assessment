from datetime import datetime, timezone

from flask import Blueprint, jsonify

from .auth import admin_required, token_required
from .db import get_db


admin_bp = Blueprint("admin", __name__)


@admin_bp.get("/summary")
@token_required
@admin_required
def summary():
    db = get_db()
    now = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    totals = db.execute(
        """SELECT
               (SELECT COUNT(*) FROM events WHERE starts_at > ?) AS upcoming_events,
               COUNT(CASE WHEN status = 'confirmed' THEN 1 END) AS confirmed_bookings,
               COUNT(CASE WHEN status = 'cancelled' THEN 1 END) AS cancelled_bookings,
               COALESCE(SUM(CASE WHEN status = 'confirmed' THEN tickets ELSE 0 END), 0) AS tickets_sold,
               COALESCE(SUM(CASE WHEN status = 'confirmed' THEN total_price ELSE 0 END), 0) AS gross_revenue
           FROM bookings""",
        (now,),
    ).fetchone()
    event_sales = db.execute(
        """SELECT e.id, e.event_code, e.name, e.starts_at, e.seats_available,
                  COUNT(CASE WHEN b.status = 'confirmed' THEN 1 END) AS confirmed_bookings,
                  COALESCE(SUM(CASE WHEN b.status = 'confirmed' THEN b.tickets ELSE 0 END), 0) AS tickets_sold,
                  COALESCE(SUM(CASE WHEN b.status = 'confirmed' THEN b.total_price ELSE 0 END), 0) AS gross_revenue
           FROM events e LEFT JOIN bookings b ON b.event_id = e.id
           GROUP BY e.id ORDER BY e.starts_at"""
    ).fetchall()
    return jsonify(**dict(totals), event_sales=[dict(row) for row in event_sales])
