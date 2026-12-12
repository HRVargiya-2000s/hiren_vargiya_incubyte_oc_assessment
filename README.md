# Evently

Evently is an event ticket booking app built for the Incubyte assessment. People can find events, book tickets, and manage their bookings. Organizers can manage events and review ticket sales.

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

## Deploy with one click

The Render Blueprint deploys the React build and Flask API as one web service. Render assigns one public URL for the app and API. The Blueprint also stores SQLite under a persistent disk so bookings survive app restarts and redeploys.

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/HRVargiya-2000s/hiren_vargiya_incubyte_oc_assessment)

1. Push the project and `render.yaml` to the `main` branch of the repository linked above.
2. Click **Deploy to Render** and connect Render to GitHub. If the repository is private, grant Render's GitHub App access to it.
3. Enter the `ADMIN_EMAIL` and `ADMIN_PASSWORD` values Render requests. Render generates `JWT_SECRET` for the service.
4. Review and approve the service and persistent disk. The disk requires a paid Render web service and has a separate storage charge; see [Render service pricing](https://render.com/pricing) and [persistent disk details](https://render.com/docs/disks) before approving.
5. When the deployment is live, open the `onrender.com` URL shown in the Render dashboard. Register a regular account to book tickets, or sign in with the configured admin account to manage events.

The first deployment provisions the service; it does not immediately open a live site without account authorization. Render requires you to review and approve resources in your account. The Blueprint disables automatic redeploys; after later code changes, use **Manual Deploy** in Render. A persistent disk is attached to one service instance, which is appropriate for this SQLite setup.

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
- Book multiple tickets when seats are available
- View and cancel your own eligible bookings
- Create, update, and delete events as an administrator
- Increase event seat counts as an administrator
- Review organizer sales totals and per-event revenue

`My tickets` lists bookings for the signed-in user only. The organizer overview shows sales totals and event-level figures.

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

The assessment PDF and the separate reference commit-history image are kept outside this repository.

## My AI Usage

I used ChatGPT while working through this assessment. It helped read the requirements, plan test-first slices, draft much of the initial backend and frontend code, write tests, diagnose failures, and refine the interface. I selected the Python, React, JWT, and SQLite stack and reviewed the code and test behavior. AI assistance sped up repetitive setup and helped explore test cases; it also meant I needed to verify generated changes carefully, especially the transaction and authorization paths. I should be able to explain the data model, transaction boundaries, token validation, and each business rule during the interview.

The conversation transcript available from this ChatGPT session is copied into [`prompts/chatgpt-session.md`](prompts/chatgpt-session.md). This ChatGPT interface does not provide a raw tool transcript export; the file records the visible conversation text used for the assessment.
