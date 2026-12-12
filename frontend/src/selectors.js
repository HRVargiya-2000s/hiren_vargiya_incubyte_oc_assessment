export function sortEvents(events, sortBy = 'date') {
  const copy = [...events];
  const comparisons = {
    date: (left, right) => new Date(left.starts_at) - new Date(right.starts_at),
    'price-low': (left, right) => left.ticket_price - right.ticket_price,
    'price-high': (left, right) => right.ticket_price - left.ticket_price,
    name: (left, right) => left.name.localeCompare(right.name),
  };
  return copy.sort(comparisons[sortBy] || comparisons.date);
}

export function filterBookings(bookings, filter = 'all', now = Date.now()) {
  return bookings.filter((booking) => {
    const startsAt = new Date(booking.starts_at).getTime();
    if (filter === 'upcoming') return booking.status === 'confirmed' && startsAt >= now;
    if (filter === 'past') return booking.status === 'confirmed' && startsAt < now;
    if (filter === 'cancelled') return booking.status === 'cancelled';
    return true;
  });
}

export function normalizeQuantity(value, seatsAvailable) {
  const seats = Math.max(0, Number(seatsAvailable) || 0);
  if (!seats) return 0;
  const quantity = Number(value);
  return Math.min(seats, Math.max(1, Number.isFinite(quantity) ? Math.floor(quantity) : 1));
}

export function ticketTotal(price, quantity) {
  return Math.round((Number(price) * Number(quantity) + Number.EPSILON) * 100) / 100;
}

export function readTheme(value) {
  return value === 'dark' ? 'dark' : 'light';
}

export function toggleHype(savedIds, eventId) {
  const key = String(eventId);
  return savedIds.some((id) => String(id) === key)
    ? savedIds.filter((id) => String(id) !== key)
    : [...savedIds, eventId];
}

export function filterHypedEvents(events, savedIds) {
  const ids = new Set(savedIds.map(String));
  return events.filter((event) => ids.has(String(event.id)));
}
