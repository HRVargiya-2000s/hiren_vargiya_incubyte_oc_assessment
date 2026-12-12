# Evently

Evently is an event ticket booking app built for the Incubyte assessment. Attendees can discover events, reserve tickets, and manage their bookings. Organizers can manage event inventory and review ticket sales.

## Live demo and login

**Deployed app:** [eventyforevents.vercel.app](https://eventyforevents.vercel.app/)

| Account | Email | Password |
| --- | --- | --- |
| Admin | `admin@example.com` | The private `ADMIN_PASSWORD` value configured in Vercel |
| Demo attendee | `demo.attendee@example.com` | `EventlyDemo123!` |

The attendee login is a public demo account with no admin permissions. The admin password is intentionally not published in this repository; get the configured value privately from the project owner. The admin email shown above is the value in the local `.env`; make sure Vercel's `ADMIN_EMAIL` matches it.

## Stack

- **Frontend:** React, HTML5, CSS3, Tailwind CSS, and Vite
- **Backend:** Python, Flask, and a REST API
- **Authentication:** signed JWT access tokens and hashed passwords
- **Database:** SQLite
- **Tests:** pytest and Node's built-in test runner

## Run locally

### Requirements

- Python 3.10 or later
- Node.js 20 or later with npm

### 1. Set up the backend and database

Run these commands from the repository root in PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

In `.env`, set a private `JWT_SECRET`, `ADMIN_EMAIL`, and `ADMIN_PASSWORD`. The admin password must have at least eight characters. Keep `.env` private; it is ignored by Git. The configured admin account is created or promoted when the app starts. Public sign-ups always create regular user accounts.

Start the Flask API from the repository root:

```powershell
py -m app.server
```

The API is available at `http://127.0.0.1:5000`. SQLite creates `instance/evently.sqlite3` automatically. Set `DATABASE` in `.env` if you want the database stored elsewhere.

### 2. Set up and run the frontend

Open a second terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Open `http://localhost:5173`. During development, Vite forwards `/api` requests to Flask on port 5000, so the browser uses both parts of the app together. Sign in with the admin account configured in `.env` to manage events, or register a regular account to book tickets.

### macOS or Linux

From the repository root, create the backend environment and configure `.env`:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` with your secret and admin credentials, then run `python -m app.server`. In another terminal, run `cd frontend`, `npm ci`, and `npm run dev`; open `http://localhost:5173`.

### Run the built app on one local URL

To try the production layout locally, build the React app and then start Flask:

```powershell
cd frontend
npm ci
npm run build
cd ..
py -m app.server
```

Open `http://127.0.0.1:5000`. Flask serves the built React app and the API from the same origin. The SQLite database remains at `instance/evently.sqlite3`.

## Deploy with Vercel

The repository is configured as a Vercel multi-service project. It builds the Vite frontend and Flask API independently and routes them through one deployment domain. Vercel Services are currently in beta; see the [Vercel Services guide](https://vercel.com/docs/services).

| Service | Repository root | Framework | Public path |
| --- | --- | --- | --- |
| `frontend` | `frontend/` | Vite | All paths except `/api/...` |
| `app` | repository root | Flask (`index:app`) | `/api/...` |

The frontend already calls relative paths such as `/api/events`. Vercel keeps that request path when it routes it to Flask, matching the existing API blueprints. The frontend is a static Vite build, so it cannot read a runtime service binding in the browser; there are no server-side calls between services and no bindings are declared. Vercel bindings are for service-to-service calls made by server-side runtime code, not browser requests or build commands. See [Vercel service routing](https://vercel.com/docs/services/routing) and [service bindings](https://vercel.com/docs/services/bindings).

### Deploy

1. Import this GitHub repository from [Vercel New Project](https://vercel.com/new).
2. Keep the project root at the repository root so Vercel can read the top-level `vercel.json` and build both services.
3. In **Project Settings → Environment Variables**, set `JWT_SECRET`, `ADMIN_NAME`, `ADMIN_EMAIL`, and `ADMIN_PASSWORD` for Production. Use a private random JWT secret and an admin password of at least eight characters.
4. Deploy the project. Vercel builds the React frontend and Flask service and provides one `.vercel.app` URL. Register a regular account to book tickets or sign in with the configured admin account to manage events.

On a fresh Vercel database, the app creates four clearly coded `DEMO-*` events and a regular attendee account so both sides of the app can be reviewed. It does not create demo bookings or sales. For local development, set `SEED_DEMO_EVENTS=1` in `.env` to create the same demo data.

### Demo login credentials

| Role | Email | Password |
| --- | --- | --- |
| Admin | The value configured as `ADMIN_EMAIL` in Vercel | The private value configured as `ADMIN_PASSWORD` in Vercel |
| Demo attendee | `demo.attendee@example.com` | `EventlyDemo123!` |

The attendee account has no admin permissions and is for assessment review only. The admin password is intentionally kept out of this public repository; share it privately with reviewers if needed. If a demo database already contains an account with the attendee email, the seed leaves that account unchanged.

Vercel Hobby is free for personal, non-commercial projects and has usage limits; see [Vercel Hobby plan details](https://vercel.com/docs/plans/hobby). Pushing a new commit to the connected GitHub branch triggers a redeploy.

To run the multi-service project locally with Vercel's router, install the Vercel CLI and run `vercel dev --local` from the repository root.

### SQLite on Vercel

Vercel Functions have a read-only filesystem except for temporary `/tmp` storage. This deployment points SQLite at `/tmp/evently.sqlite3` so the app can start, but the database is not durable: it can be reset when a function instance is replaced, and separate function instances can have separate database files. This setup is suitable for a visual assessment demo, not dependable ticket inventory or booking records. See [Vercel Function filesystem limits](https://vercel.com/docs/functions/runtimes#file-system-support).

For durable bookings on Vercel, the app needs a hosted database. A SQLite-compatible hosted service such as Turso would require adapting the current direct Python `sqlite3` connection code; it would no longer be a local SQLite database file.

## Tests

From the repository root, with the Python virtual environment active:

```powershell
py -m pytest -q
```

Run frontend tests and create a production build:

```powershell
cd frontend
npm ci
npm test
npm run build
```

The backend tests use temporary SQLite databases and do not modify the local app database. See [`test-report.md`](test-report.md) for the latest results.

## Features

- Register and sign in using JWT authentication
- Browse and search events by name, venue, category, date, and price
- Sort events by date, price, or name
- Save events to the account-specific `My Hype` list
- Review event dates, venues, availability, ticket quantity, and the live reservation total before booking
- Choose multiple tickets, capped at remaining inventory
- Start fresh Vercel demos with four sample events and a non-admin attendee login, without fabricated bookings or sales
- Switch between light and dark themes; the preference is saved in the browser
- View and cancel your own eligible bookings
- Create, update, and delete events as an administrator
- Increase event seat counts as an administrator
- Review organizer sales totals and per-event revenue

`My tickets` lists bookings for the signed-in user only. The organizer overview shows sales totals and event-level figures. Saved events are kept in browser storage per account on the current browser.

## API outline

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
| `GET` | `/api/admin/summary` | View organizer totals and per-event sales (admin) |

Event and booking endpoints require a bearer token. Event creation, updates, deletion, seat increases, and the organizer summary also require the admin role.

## TDD and Git history

Work is organized in small kata steps: a focused `test:` commit specifies behavior, followed by an implementation commit such as `feat:` or `fix:`. Documentation and setup changes use `docs:` or `setup:`. The commit history includes an AI co-author trailer as required by the assessment.

## Screenshots

### Organizer dashboard

![Organizer sales overview](docs/screenshots/organizer-overview.png)

### My tickets

![Booking list with status filters](docs/screenshots/my-tickets.png)


## My AI Usage

I used ChatGPT while working through this assessment. It helped read the requirements, plan test-first slices, draft much of the initial backend and frontend code, write tests, diagnose failures, and refine the interface. I selected the Python, React, JWT, and SQLite stack and reviewed the code and test behavior. AI assistance sped up repetitive setup and helped explore test cases; it also meant I needed to verify generated changes carefully, especially the transaction and authorization paths. I should be able to explain the data model, transaction boundaries, token validation, and each business rule during the interview.

