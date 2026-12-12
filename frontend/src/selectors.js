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
