import test from 'node:test';
import assert from 'node:assert/strict';

import { filterBookings, sortEvents } from '../src/selectors.js';


const events = [
  { name: 'Cedar', starts_at: '2027-06-10T20:00:00Z', ticket_price: 80 },
  { name: 'Apple', starts_at: '2027-06-08T20:00:00Z', ticket_price: 30 },
  { name: 'Birch', starts_at: '2027-06-09T20:00:00Z', ticket_price: 50 },
];


test('events can be sorted by date, price, or name without changing the source array', () => {
  assert.deepEqual(sortEvents(events, 'date').map((event) => event.name), ['Apple', 'Birch', 'Cedar']);
  assert.deepEqual(sortEvents(events, 'price-low').map((event) => event.name), ['Apple', 'Birch', 'Cedar']);
  assert.deepEqual(sortEvents(events, 'price-high').map((event) => event.name), ['Cedar', 'Birch', 'Apple']);
  assert.deepEqual(sortEvents(events, 'name').map((event) => event.name), ['Apple', 'Birch', 'Cedar']);
  assert.deepEqual(events.map((event) => event.name), ['Cedar', 'Apple', 'Birch']);
});


test('booking filters separate upcoming, past, and cancelled bookings', () => {
  const now = Date.parse('2027-06-09T12:00:00Z');
  const bookings = [
    { id: 1, status: 'confirmed', starts_at: '2027-06-10T20:00:00Z' },
    { id: 2, status: 'confirmed', starts_at: '2027-06-08T20:00:00Z' },
    { id: 3, status: 'cancelled', starts_at: '2027-06-11T20:00:00Z' },
  ];

  assert.deepEqual(filterBookings(bookings, 'all', now).map((booking) => booking.id), [1, 2, 3]);
  assert.deepEqual(filterBookings(bookings, 'upcoming', now).map((booking) => booking.id), [1]);
  assert.deepEqual(filterBookings(bookings, 'past', now).map((booking) => booking.id), [2]);
  assert.deepEqual(filterBookings(bookings, 'cancelled', now).map((booking) => booking.id), [3]);
});
