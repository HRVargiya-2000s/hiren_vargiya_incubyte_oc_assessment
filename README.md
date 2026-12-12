# Evently

Evently is an event ticket booking app built for the Incubyte assessment. It uses a small Flask API with SQLite and a React single page frontend styled with CSS and Tailwind.

Users can discover and filter upcoming events, book tickets, and cancel a booking before the event starts. An admin can create, edit, and delete events and increase the available seats. The API checks ticket counts and inventory in a SQLite transaction, and each booking keeps the ticket price from the time it was made.

## Stack

- Python 3.10 or later, Flask, SQLite
- HMAC signed JWTs for API authentication
- React, HTML5, CSS3, Tailwind CSS, and Vite
- Pytest and Flask's test client

## Run locally

From the repository root, create and activate a virtual environment, then install the Python packages:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
```

Copy `.env.example` to `.env`, then set the API and initial admin settings. Use a private random value for `JWT_SECRET` and choose your own admin password. The app reads `.env` at startup.

```powershell
$env:JWT_SECRET = "use-a-long-random-secret-here"
$env:ADMIN_NAME = "Event Admin"
$env:ADMIN_EMAIL = "admin@example.com"
$env:ADMIN_PASSWORD = "choose-a-password-at-least-8-characters"
py -m app.server
```

The API listens on `http://127.0.0.1:5000`. The database is created at `instance/evently.sqlite3`. On startup, Evently creates or promotes the configured admin account. Public registration always creates a regular user.

In a second terminal, install and run the frontend:

```powershell
cd frontend
npm ci
npm run dev
```

Open `http://localhost:5173`. Vite forwards `/api` requests to the Flask server. Sign in with the admin settings above to add events, or create a regular account to book tickets.

## Run the tests

From the repository root, with the virtual environment active:

```powershell
py -m pytest -q
```

The tests use temporary SQLite databases; they do not modify the local app database.
The latest backend test result is recorded in [`test-report.md`](test-report.md).

The frontend helper tests use Node's built-in test runner:

```powershell
cd frontend
npm test
npm run build
```

## API outline

All event and booking routes require a bearer token. Event creation, updates, deletion, and seat increases also require the admin role.

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/api/auth/register` | Create a regular user account |
| `POST` | `/api/auth/login` | Sign in and receive a JWT |
| `GET` | `/api/events` | List upcoming events |
| `GET` | `/api/events/search` | Filter by text, venue, category, date, and price |
| `POST` | `/api/events` | Add an event (admin) |
| `PUT` | `/api/events/:id` | Update an event (admin) |
| `DELETE` | `/api/events/:id` | Delete an event without bookings (admin) |
| `POST` | `/api/events/:id/add-seats` | Increase available seats (admin) |
| `POST` | `/api/events/:id/book` | Book one or more tickets |
| `GET` | `/api/bookings/me` | List the signed-in user's bookings |
| `POST` | `/api/bookings/:id/cancel` | Cancel an owned booking before its event starts |
| `GET` | `/api/admin/summary` | View organizer sales totals and per-event sales (admin) |

## TDD and Git history

The backend is built in small kata steps. Behavior tests are committed before focused implementation changes, and regression fixes have their own `test:` and `fix:` commits. Commit messages include an AI co-author trailer as required by the assessment. The history shows the red and green steps rather than one final bulk change.

## Screenshots

### Organizer dashboard

![Organizer sales overview](docs/screenshots/organizer-overview.png)

### My tickets

![Booking list with status filters](docs/screenshots/my-tickets.png)

The assessment PDF and the separate reference commit-history image are kept outside this repository.

## My AI Usage

I used ChatGPT while working through this assessment. It helped read the requirements, plan test-first slices, draft much of the initial backend and frontend code, write tests, diagnose failures, and refine the interface. I selected the Python, React, JWT, and SQLite stack and reviewed the code and test behavior. AI assistance sped up repetitive setup and helped explore test cases; it also meant I needed to verify generated changes carefully, especially the transaction and authorization paths. I should be able to explain the data model, transaction boundaries, token validation, and each business rule during the interview.

The conversation transcript available from this ChatGPT session is copied into [`prompts/chatgpt-session.md`](prompts/chatgpt-session.md). This ChatGPT interface does not provide a raw tool transcript export; the file records the visible conversation text used for the assessment.
