import test from 'node:test';
import assert from 'node:assert/strict';

import { filterBookings, filterHypedEvents, normalizeQuantity, readTheme, sortEvents, ticketTotal, toggleHype } from '../src/selectors.js';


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

test('ticket quantity stays within the available seat count', () => {
  assert.equal(normalizeQuantity(3, 8), 3);
  assert.equal(normalizeQuantity(0, 8), 1);
  assert.equal(normalizeQuantity(12, 8), 8);
  assert.equal(normalizeQuantity(2, 0), 0);
});

test('ticket total uses the selected quantity and price', () => {
  assert.equal(ticketTotal(125.5, 3), 376.5);
  assert.equal(ticketTotal(125.5, 0), 0);
});

test('saved theme accepts only light or dark and defaults to light', () => {
  assert.equal(readTheme('dark'), 'dark');
  assert.equal(readTheme('light'), 'light');
  assert.equal(readTheme('system'), 'light');
  assert.equal(readTheme(null), 'light');
});

test('hype toggling adds and removes an event without mutating saved ids', () => {
  const saved = [2];
  assert.deepEqual(toggleHype(saved, 1), [2, 1]);
  assert.deepEqual(toggleHype(saved, 2), []);
  assert.deepEqual(saved, [2]);
});

test('hyped event view only returns saved events in the original order', () => {
  const items = [{ id: 1 }, { id: 2 }, { id: 3 }];
  assert.deepEqual(filterHypedEvents(items, [3, 1]), [{ id: 1 }, { id: 3 }]);
  assert.deepEqual(filterHypedEvents(items, []), []);
});
