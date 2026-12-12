import { useEffect, useMemo, useState } from 'react';
import { filterBookings, filterHypedEvents, normalizeQuantity, readTheme, sortEvents, ticketTotal, toggleHype } from './selectors.js';

const savedUser = () => {
  try { return JSON.parse(localStorage.getItem('evently_user') || 'null'); }
  catch { return null; }
};

const savedHype = (email = '') => {
  try {
    const saved = JSON.parse(localStorage.getItem(`evently_hype_${email}`) || '[]');
    return Array.isArray(saved) ? saved : [];
  }
  catch { return []; }
};

async function api(path, { token, ...options } = {}) {
  const response = await fetch(path, {
    ...options,
    headers: {
      ...(options.body ? { 'Content-Type': 'application/json' } : {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  });
  const body = response.status === 204 ? null : await response.json().catch(() => null);
  if (!response.ok) throw new Error(body?.error || 'Something went wrong. Please try again.');
  return body;
}

const formatDate = (value) => new Intl.DateTimeFormat('en', {
  weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit',
}).format(new Date(value));

const money = (value) => new Intl.NumberFormat('en', {
  style: 'currency', currency: 'INR', maximumFractionDigits: 2,
}).format(value);

function App() {
  const [token, setToken] = useState(localStorage.getItem('evently_token') || '');
  const [user, setUser] = useState(savedUser);
  const [page, setPage] = useState('events');
  const [events, setEvents] = useState([]);
  const [bookings, setBookings] = useState([]);
  const [summary, setSummary] = useState(null);
  const [sortBy, setSortBy] = useState('date');
  const [bookingFilter, setBookingFilter] = useState('all');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [query, setQuery] = useState({ q: '', category: '', venue: '', from_date: '', to_date: '', min_price: '', max_price: '' });
  const [quantities, setQuantities] = useState({});
  const [adminOpen, setAdminOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [theme, setTheme] = useState(() => readTheme(localStorage.getItem('evently_theme')));
  const [eventView, setEventView] = useState('upcoming');
  const [hypedIds, setHypedIds] = useState(() => savedHype(savedUser()?.email));
  const [selectedEvent, setSelectedEvent] = useState(null);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem('evently_theme', theme);
  }, [theme]);

  useEffect(() => {
    if (user?.email) localStorage.setItem(`evently_hype_${user.email}`, JSON.stringify(hypedIds));
  }, [hypedIds, user?.email]);

  const loadEvents = async (filters = null) => {
    if (!token) return;
    setLoading(true);
    setError('');
    try {
      const values = filters || {};
      const params = new URLSearchParams(Object.entries(values).filter(([, value]) => value !== ''));
      const path = params.size ? `/api/events/search?${params}` : '/api/events';
      setEvents(await api(path, { token }));
    } catch (problem) { setError(problem.message); }
    finally { setLoading(false); }
  };

  const loadBookings = async () => {
    if (!token) return;
    try { setBookings(await api('/api/bookings/me', { token })); }
    catch (problem) { setError(problem.message); }
  };

  const loadSummary = async () => {
    if (user?.role !== 'admin') return;
    try { setSummary(await api('/api/admin/summary', { token })); }
    catch (problem) { setError(problem.message); }
  };

  useEffect(() => {
    if (token) {
      loadEvents();
      loadBookings();
      if (user?.role === 'admin') loadSummary();
    }
  }, [token, user?.role]);

  const setMessage = (message) => {
    setNotice(message);
    window.setTimeout(() => setNotice(''), 3200);
  };

  const signIn = (session) => {
    localStorage.setItem('evently_token', session.access_token);
    localStorage.setItem('evently_user', JSON.stringify(session.user));
    setToken(session.access_token);
    setUser(session.user);
    setHypedIds(savedHype(session.user.email));
  };

  const signOut = () => {
    localStorage.removeItem('evently_token');
    localStorage.removeItem('evently_user');
    setToken(''); setUser(null); setEvents([]); setBookings([]); setPage('events');
  };

  const search = (event) => {
    event.preventDefault();
    const filters = Object.fromEntries(Object.entries(query).map(([key, value]) => [key, value.trim()]));
    loadEvents(filters);
  };

  const book = async (eventItem) => {
    const tickets = Number(quantities[eventItem.id] || 1);
    try {
      await api(`/api/events/${eventItem.id}/book`, { token, method: 'POST', body: JSON.stringify({ tickets }) });
      setMessage('Your tickets are confirmed. See you there.');
      setSelectedEvent(null);
      await Promise.all([loadEvents(), loadBookings(), loadSummary()]);
    } catch (problem) { setError(problem.message); }
  };

  const cancel = async (booking) => {
    try {
      await api(`/api/bookings/${booking.id}/cancel`, { token, method: 'POST' });
      setMessage('Booking cancelled and seats returned.');
      await Promise.all([loadBookings(), loadEvents(), loadSummary()]);
    } catch (problem) { setError(problem.message); }
  };

  const saveEvent = async (event, formData) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const startsAt = new Date(form.get('starts_at')).toISOString();
    const payload = {
      event_code: form.get('event_code').trim(), name: form.get('name').trim(),
      venue: form.get('venue').trim(), category: form.get('category'), starts_at: startsAt,
      ticket_price: Number(form.get('ticket_price')), seats_available: Number(form.get('seats_available')),
    };
    try {
      if (editing) {
        await api(`/api/events/${editing.id}`, { token, method: 'PUT', body: JSON.stringify(payload) });
        setMessage('Event details saved.');
      } else {
        await api('/api/events', { token, method: 'POST', body: JSON.stringify(payload) });
        setMessage('Event added.');
      }
      setEditing(null); setAdminOpen(false); await Promise.all([loadEvents(), loadSummary()]);
    } catch (problem) { setError(problem.message); }
  };

  const removeEvent = async (eventItem) => {
    if (!window.confirm(`Delete ${eventItem.name}?`)) return;
    try {
      await api(`/api/events/${eventItem.id}`, { token, method: 'DELETE' });
      setMessage('Event deleted.'); await Promise.all([loadEvents(), loadSummary()]);
    } catch (problem) { setError(problem.message); }
  };

  const addSeats = async (eventItem, seats) => {
    try {
      await api(`/api/events/${eventItem.id}/add-seats`, { token, method: 'POST', body: JSON.stringify({ seats }) });
      setMessage('Seats added.'); await Promise.all([loadEvents(), loadSummary()]);
    } catch (problem) { setError(problem.message); }
  };

  const startEditing = (eventItem) => {
    setEditing({ ...eventItem, starts_at: new Date(eventItem.starts_at).toISOString().slice(0, 16) });
    setAdminOpen(true);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const heading = useMemo(() => page === 'bookings' ? 'Your plans, in one place.' : 'Make a night of it.', [page]);
  const sortedEvents = useMemo(() => sortEvents(events, sortBy), [events, sortBy]);
  const visibleEvents = useMemo(() => eventView === 'hyped' ? filterHypedEvents(sortedEvents, hypedIds) : sortedEvents, [sortedEvents, eventView, hypedIds]);
  const visibleBookings = useMemo(() => filterBookings(bookings, bookingFilter), [bookings, bookingFilter]);

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="wordmark" href="#top" onClick={() => setPage('events')}><span className="mark">e</span> evently</a>
        <nav className="topnav" aria-label="Main navigation">
          {token && <>
            <button className={page === 'events' ? 'nav-link active' : 'nav-link'} onClick={() => setPage('events')}>Discover</button>
            <button className={page === 'bookings' ? 'nav-link active' : 'nav-link'} onClick={() => { setPage('bookings'); loadBookings(); }}>My tickets</button>
          </>}
        </nav>
        <div className="topbar-right">
          <button className="theme-toggle" type="button" aria-label={`Switch to ${theme === 'light' ? 'dark' : 'light'} theme`} onClick={() => setTheme(theme === 'light' ? 'dark' : 'light')}>{theme === 'light' ? '☾' : '☀'}<span>{theme === 'light' ? 'Dark' : 'Light'}</span></button>
          {user?.role === 'admin' && <button className="admin-link" onClick={() => { setPage('events'); setEditing(null); setAdminOpen(!adminOpen); }}>Manage events</button>}
          {user ? <><span className="user-name">{user.name}</span><button className="avatar" aria-label="Sign out" title="Sign out" onClick={signOut}>{user.name.slice(0, 1).toUpperCase()}</button></> : <span className="eyebrow">A little more life, offline</span>}
        </div>
      </header>

      <main id="top">
        {!token ? (
          <AuthPanel onSignedIn={signIn} />
        ) : <>
          <section className="hero wrap">
            <div className="hero-copy">
              <div className="eyebrow"><span className="spark">✳</span> GOOD THINGS ARE HAPPENING</div>
              <h1>{heading.split(' ').slice(0, -2).join(' ')}<br /><em>{heading.split(' ').slice(-2).join(' ')}</em></h1>
              <p>{page === 'bookings' ? 'All the details for the things you have coming up.' : 'Find your people, pick a date, and get out there.'}</p>
            </div>
            <div className="hero-art" aria-hidden="true">
              <div className="art-sun" /><div className="art-line line-one" /><div className="art-line line-two" />
              <span className="art-type">A night<br />well spent.</span>
              <span className="art-note">SINCE THIS WEEKEND</span>
            </div>
          </section>

          {user?.role === 'admin' && page === 'events' && <AdminOverview summary={summary} />}

          {page === 'events' ? <>
            <section className="wrap search-wrap">
              <form className="search-panel" onSubmit={search}>
                <label className="search-main"><span className="field-label">LOOKING FOR</span><input value={query.q} onChange={(e) => setQuery({ ...query, q: e.target.value })} placeholder="An artist, place, or feeling" /></label>
                <label><span className="field-label">CATEGORY</span><select value={query.category} onChange={(e) => setQuery({ ...query, category: e.target.value })}><option value="">Anything</option><option>concert</option><option>conference</option><option>sports</option><option>theatre</option></select></label>
            <button className="button button-dark search-button transition-colors duration-200" type="submit">Find events <span>↗</span></button>
              </form>
              <details className="more-filters">
                <summary>More ways to find something <span>⌄</span></summary>
                <form className="filter-row" onSubmit={search}>
                  <label><span className="field-label">VENUE</span><input value={query.venue} onChange={(e) => setQuery({ ...query, venue: e.target.value })} placeholder="Anywhere" /></label>
                  <label><span className="field-label">FROM</span><input type="date" value={query.from_date} onChange={(e) => setQuery({ ...query, from_date: e.target.value })} /></label>
                  <label><span className="field-label">TO</span><input type="date" value={query.to_date} onChange={(e) => setQuery({ ...query, to_date: e.target.value })} /></label>
                  <label><span className="field-label">MIN PRICE</span><input type="number" min="0" value={query.min_price} onChange={(e) => setQuery({ ...query, min_price: e.target.value })} placeholder="No minimum" /></label>
                  <label><span className="field-label">MAX PRICE</span><input type="number" min="0" value={query.max_price} onChange={(e) => setQuery({ ...query, max_price: e.target.value })} placeholder="No maximum" /></label>
                  <button className="button button-outline" type="submit">Apply filters</button>
                </form>
              </details>
            </section>

            {adminOpen && user.role === 'admin' && <AdminForm editing={editing} onClose={() => { setAdminOpen(false); setEditing(null); }} onSave={saveEvent} />}

            <section className="wrap event-section">
              <div className="section-heading"><div><span className="eyebrow">THE GOOD STUFF</span><h2>{eventView === 'hyped' ? 'Your saved events' : 'Coming up soon'}</h2></div><div className="section-tools"><label className="sort-control"><span className="field-label">SORT BY</span><select value={sortBy} onChange={(event) => setSortBy(event.target.value)}><option value="date">Date</option><option value="price-low">Price: low to high</option><option value="price-high">Price: high to low</option><option value="name">Name</option></select></label><span className="event-count">{visibleEvents.length} {visibleEvents.length === 1 ? 'event' : 'events'}</span></div></div>
              <div className="event-view-tabs" role="tablist" aria-label="Event list">
                <button role="tab" aria-selected={eventView === 'upcoming'} className={eventView === 'upcoming' ? 'event-view-tab active' : 'event-view-tab'} onClick={() => setEventView('upcoming')}>All upcoming <span>{events.length}</span></button>
                <button role="tab" aria-selected={eventView === 'hyped'} className={eventView === 'hyped' ? 'event-view-tab active' : 'event-view-tab'} onClick={() => setEventView('hyped')}>My Hype <span>{hypedIds.length}</span></button>
              </div>
              {error && <ErrorNotice message={error} onClose={() => setError('')} />}
              {loading ? <div className="empty-state">Finding the good stuff…</div> : visibleEvents.length ? <div className="event-grid">
                {visibleEvents.map((item, index) => <EventCard key={item.id} item={item} index={index} isHyped={hypedIds.some((id) => String(id) === String(item.id))} onToggleHype={() => setHypedIds((current) => toggleHype(current, item.id))} onDetails={() => setSelectedEvent(item)} isAdmin={user.role === 'admin'} onEdit={() => startEditing(item)} onDelete={() => removeEvent(item)} onAddSeats={(seats) => addSeats(item, seats)} />)}
              </div> : <div className="empty-state"><span className="empty-spark">✳</span><h3>{eventView === 'hyped' ? 'No saved events yet.' : 'Nothing on the calendar just yet.'}</h3><p>{eventView === 'hyped' ? 'Save events you like and they’ll be waiting here.' : 'Try a different search or check back in a little while.'}</p></div>}
            </section>
          </> : <section className="wrap event-section booking-section">
            <div className="section-heading"><div><span className="eyebrow">YOUR TICKET STUBS</span><h2>My tickets</h2></div><span className="event-count">{visibleBookings.length} shown · {bookings.length} total</span></div>
            {error && <ErrorNotice message={error} onClose={() => setError('')} />}
            <div className="booking-filters" role="tablist" aria-label="Filter bookings">{[['all', 'All'], ['upcoming', 'Upcoming'], ['past', 'Past'], ['cancelled', 'Cancelled']].map(([value, label]) => <button key={value} role="tab" aria-selected={bookingFilter === value} className={bookingFilter === value ? 'booking-filter active' : 'booking-filter'} onClick={() => setBookingFilter(value)}>{label}<span>{filterBookings(bookings, value).length}</span></button>)}</div>
            {visibleBookings.length ? <div className="booking-list">{visibleBookings.map((booking) => <BookingRow key={booking.id} booking={booking} onCancel={() => cancel(booking)} />)}</div> : bookings.length ? <div className="empty-state compact"><h3>No {bookingFilter} bookings.</h3><p>Try another filter to see the rest of your tickets.</p></div> : <div className="empty-state"><span className="empty-spark">✳</span><h3>Your next story starts here.</h3><p>You haven't booked anything yet. Go find something worth leaving home for.</p><button className="text-button" onClick={() => setPage('events')}>Explore events <span>↗</span></button></div>}
          </section>}
        </>}
      </main>

      {selectedEvent && <EventDetails item={selectedEvent} quantity={normalizeQuantity(quantities[selectedEvent.id] || 1, selectedEvent.seats_available)} onQuantity={(value) => setQuantities({ ...quantities, [selectedEvent.id]: normalizeQuantity(value, selectedEvent.seats_available) })} onBook={() => book(selectedEvent)} onClose={() => setSelectedEvent(null)} />}
      <footer className="footer wrap"><a className="wordmark footer-brand" href="#top"><span className="mark">e</span> evently</a><span>Find a reason to go out.</span><span>Made for good nights.</span></footer>
      {notice && <div className="toast" role="status">{notice}<span>✓</span></div>}
    </div>
  );
}

function AdminOverview({ summary }) {
  if (!summary) return <section className="wrap organizer-overview loading-overview"><span className="eyebrow">ORGANIZER VIEW</span><p>Loading ticket sales…</p></section>;
  const leadingEvents = [...summary.event_sales]
    .sort((left, right) => right.gross_revenue - left.gross_revenue)
    .slice(0, 3);
  return <section className="wrap organizer-overview">
    <div className="overview-heading"><div><span className="eyebrow">ORGANIZER VIEW</span><h2>How it’s going</h2></div><span className="overview-note">Across your events</span></div>
    <div className="overview-metrics">
      <Metric label="UPCOMING EVENTS" value={summary.upcoming_events} />
      <Metric label="TICKETS SOLD" value={summary.tickets_sold} />
      <Metric label="CONFIRMED BOOKINGS" value={summary.confirmed_bookings} />
      <Metric label="GROSS REVENUE" value={money(summary.gross_revenue)} />
    </div>
    {leadingEvents.length > 0 && <div className="sales-table-wrap"><div className="sales-table-heading"><span className="eyebrow">EVENT SALES</span><span className="overview-note">Cancelled bookings aren’t counted</span></div><table className="sales-table"><thead><tr><th>Event</th><th>Bookings</th><th>Tickets</th><th>Revenue</th></tr></thead><tbody>{leadingEvents.map((event) => <tr key={event.id}><td><strong>{event.name}</strong><span>{event.event_code}</span></td><td>{event.confirmed_bookings}</td><td>{event.tickets_sold}</td><td>{money(event.gross_revenue)}</td></tr>)}</tbody></table></div>}
  </section>;
}

function Metric({ label, value }) {
  return <div className="overview-metric"><span className="field-label">{label}</span><strong>{value}</strong></div>;
}

function AuthPanel({ onSignedIn }) {
  const [mode, setMode] = useState('login');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const submit = async (event) => {
    event.preventDefault(); setBusy(true); setError('');
    const form = new FormData(event.currentTarget);
    const payload = { email: form.get('email'), password: form.get('password') };
    if (mode === 'register') payload.name = form.get('name');
    try {
      const session = await api(`/api/auth/${mode === 'login' ? 'login' : 'register'}`, { method: 'POST', body: JSON.stringify(payload) });
      onSignedIn(session);
    } catch (problem) { setError(problem.message); }
    finally { setBusy(false); }
  };

  return <section className="auth-layout wrap">
    <div className="auth-story">
      <div className="eyebrow"><span className="spark">✳</span> A GOOD NIGHT STARTS SOMEWHERE</div>
      <h1>Plans worth<br /><em>getting dressed for.</em></h1>
      <p>Small rooms, big voices, one more song. Find the things happening around you and make a night of it.</p>
      <div className="story-note"><span className="note-dash" /> A place for the things you’ll remember.</div>
    </div>
    <div className="auth-card">
      <div className="auth-card-top"><span className="eyebrow">YOUR NEXT PLAN</span><span className="auth-dot" /></div>
      <h2>{mode === 'login' ? 'Welcome back.' : 'Come on in.'}</h2>
      <p className="auth-intro">{mode === 'login' ? 'Pick up where your good nights left off.' : 'Create an account and find something to look forward to.'}</p>
      <form onSubmit={submit} className="auth-form">
        {mode === 'register' && <label>Your name<input name="name" placeholder="How should we call you?" required autoComplete="name" /></label>}
        <label>Email address<input name="email" type="email" placeholder="you@example.com" required autoComplete="email" /></label>
        <label>Password<input name="password" type="password" placeholder="At least 8 characters" required minLength="8" autoComplete={mode === 'login' ? 'current-password' : 'new-password'} /></label>
        {error && <p className="form-error" role="alert">{error}</p>}
        <button className="button button-dark full-button" disabled={busy}>{busy ? 'One moment…' : mode === 'login' ? 'Sign in' : 'Create account'} <span>↗</span></button>
      </form>
      <div className="auth-switch">{mode === 'login' ? 'New around here?' : 'Already have an account?'} <button onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setError(''); }}>{mode === 'login' ? 'Create an account' : 'Sign in'}</button></div>
      <div className="card-foot"><span>✳</span> No scrolling forever. Just good plans.</div>
    </div>
  </section>;
}

function EventCard({ item, index, isHyped, onToggleHype, onDetails, isAdmin, onEdit, onDelete, onAddSeats }) {
  const [seatCount, setSeatCount] = useState(20);
  const started = new Date(item.starts_at) <= new Date();
  const palettes = ['peach', 'blue', 'green', 'lilac'];
  const label = item.category || 'live';
  return <article className={`event-card ${palettes[index % palettes.length]}`}>
    <div className={`event-poster ${palettes[index % palettes.length]}`}>
      <span className="poster-category">{label}</span>
      <span className="poster-word">{item.name.split(' ')[0]}</span>
      <span className="poster-index">NO. {String(index + 1).padStart(2, '0')}</span>
      <span className="poster-orbit" />
    </div>
    <div className="event-card-content">
      <div className="event-card-heading"><span className="event-date">{formatDate(item.starts_at)}</span><button className={isHyped ? 'hype-button active' : 'hype-button'} type="button" aria-pressed={isHyped} aria-label={`${isHyped ? 'Remove' : 'Save'} ${item.name} ${isHyped ? 'from' : 'to'} My Hype`} onClick={onToggleHype}>{isHyped ? 'Saved' : 'Save event'}</button></div>
      <h3>{item.name}</h3>
      <p className="event-venue">{item.venue}</p>
      <p className="event-availability">{item.seats_available ? `${item.seats_available} seats available` : 'Sold out'}{started ? ' (event started)' : ''}</p>
      <div className="event-card-bottom"><div className="event-price"><span>Book from</span><strong>{money(item.ticket_price)}</strong><small>per ticket</small></div>
        <div className="event-actions"><button className="details-button" onClick={onDetails}>Event details</button><button className="book-button" onClick={onDetails} disabled={!item.seats_available || started}>{item.seats_available && !started ? 'Reserve pass' : 'Unavailable'} <span aria-hidden="true">&rarr;</span></button></div>
      </div>
      {isAdmin && <div className="admin-card-actions"><button onClick={onEdit}>Edit</button><form className="add-seats-form" onSubmit={(event) => { event.preventDefault(); onAddSeats(seatCount); }}><input aria-label={`Seats to add for ${item.name}`} type="number" min="1" value={seatCount} onChange={(event) => setSeatCount(Number(event.target.value))} /><button type="submit">Add seats</button></form><button onClick={onDelete}>Delete</button></div>}
    </div>
  </article>;
}

function EventDetails({ item, quantity, onQuantity, onBook, onClose }) {
  const started = new Date(item.starts_at) <= new Date();
  const adjustQuantity = (change) => onQuantity(normalizeQuantity(quantity + change, item.seats_available));
  useEffect(() => {
    const closeOnEscape = (event) => { if (event.key === 'Escape') onClose(); };
    window.addEventListener('keydown', closeOnEscape);
    return () => window.removeEventListener('keydown', closeOnEscape);
  }, [onClose]);
  return <div className="dialog-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}>
    <section className="event-dialog" role="dialog" aria-modal="true" aria-labelledby="event-dialog-title">
      <button className="dialog-close" type="button" onClick={onClose} aria-label="Close event details">&times;</button>
      <div className="dialog-poster"><span className="poster-category">{item.category || 'Live event'}</span><span className="poster-word">{item.name.split(' ')[0]}</span><span className="poster-orbit" /></div>
      <div className="dialog-content">
        <span className="eyebrow">{item.event_code} &middot; {item.category || 'EVENT'}</span>
        <h2 id="event-dialog-title">{item.name}</h2>
        <div className="dialog-facts"><p><span>Date and time</span><strong>{formatDate(item.starts_at)}</strong></p><p><span>Venue</span><strong>{item.venue}</strong></p><p><span>Availability</span><strong>{item.seats_available ? `${item.seats_available} seats left` : 'Sold out'}</strong></p></div>
        <div className="reservation-box"><div><span className="field-label">TICKETS</span><div className="quantity-stepper"><button type="button" aria-label="Remove one ticket" disabled={quantity <= 1} onClick={() => adjustQuantity(-1)}>&minus;</button><output aria-live="polite">{quantity}</output><button type="button" aria-label="Add one ticket" disabled={quantity >= item.seats_available} onClick={() => adjustQuantity(1)}>+</button></div></div><div className="reservation-total"><span>{money(item.ticket_price)} each</span><strong>{money(ticketTotal(item.ticket_price, quantity))}</strong></div></div>
        <button className="button button-dark dialog-book" type="button" disabled={!item.seats_available || started} onClick={onBook}>{started ? 'Event has started' : item.seats_available ? `Reserve ${quantity} ${quantity === 1 ? 'ticket' : 'tickets'}` : 'Sold out'}<span>{!started && item.seats_available ? <>&rarr;</> : ''}</span></button>
      </div>
    </section>
  </div>;
}
function BookingRow({ booking, onCancel }) {
  const canCancel = booking.status === 'confirmed' && new Date(booking.starts_at) > new Date();
  return <article className="booking-row">
    <div className="booking-date-tile"><span>{new Intl.DateTimeFormat('en', { month: 'short' }).format(new Date(booking.starts_at)).toUpperCase()}</span><strong>{new Date(booking.starts_at).getDate()}</strong></div>
    <div className="booking-main"><div className="eyebrow">{booking.event_code} <span className={`status-dot ${booking.status}`} /> {booking.status}</div><h3>{booking.name}</h3><p>{formatDate(booking.starts_at)} <span>·</span> {booking.venue}</p></div>
    <div className="booking-meta"><span>{booking.tickets} {booking.tickets === 1 ? 'ticket' : 'tickets'}</span><strong>{money(booking.total_price)}</strong></div>
    {canCancel && <button className="cancel-button" onClick={onCancel}>Cancel booking</button>}
  </article>;
}

function AdminForm({ editing, onClose, onSave }) {
  const [error, setError] = useState('');
  return <section className="wrap admin-panel">
    <div className="admin-heading"><div><span className="eyebrow">FOR THE ORGANISERS</span><h2>{editing ? 'Edit event' : 'Put something on'}</h2></div><button className="close-button" onClick={onClose}>Close ×</button></div>
    <form className="admin-form" onSubmit={(event) => { setError(''); onSave(event).catch?.(setError); }}>
      <label>Event code<input name="event_code" defaultValue={editing?.event_code || ''} placeholder="NIGHT-001" required /></label>
      <label>Event name<input name="name" defaultValue={editing?.name || ''} placeholder="A good evening" required /></label>
      <label>Venue<input name="venue" defaultValue={editing?.venue || ''} placeholder="Somewhere nice" required /></label>
      <label>Category<select name="category" defaultValue={editing?.category || 'concert'}><option>concert</option><option>conference</option><option>sports</option><option>theatre</option></select></label>
      <label>Date and time<input type="datetime-local" name="starts_at" defaultValue={editing?.starts_at || ''} required /></label>
      <label>Ticket price<input type="number" name="ticket_price" min="0" step="0.01" defaultValue={editing?.ticket_price ?? ''} required /></label>
      <label>Seats available<input type="number" name="seats_available" min="0" step="1" defaultValue={editing?.seats_available ?? ''} required /></label>
      <div className="admin-form-actions"><button type="button" className="button button-outline" onClick={onClose}>Never mind</button><button className="button button-dark">{editing ? 'Save event' : 'Add event'} <span>↗</span></button></div>
      {error && <p className="form-error">{error}</p>}
    </form>
  </section>;
}

function ErrorNotice({ message, onClose }) {
  return <div className="error-notice" role="alert"><span>{message}</span><button onClick={onClose} aria-label="Dismiss error">×</button></div>;
}

export default App;
