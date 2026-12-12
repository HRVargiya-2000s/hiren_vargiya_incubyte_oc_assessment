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

## Free deployment with PythonAnywhere

PythonAnywhere's free account can run this Flask app and keep its SQLite file in the persistent home directory. It provides one web app and up to 512 MiB of storage; free web apps expire after one month and need to be renewed from the account. Check the [current free account limits](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/) before deploying.

This is a one-time manual setup rather than a one-click deploy. After setup, the frontend and API use the same public URL from your PythonAnywhere account. The site uses a `pythonanywhere.com` subdomain; custom domains require a paid account.

### 1. Create the free web app

Create a [free PythonAnywhere account](https://www.pythonanywhere.com/registration/register/beginner/). In **Web**, choose **Add a new web app**, select **Manual configuration**, and choose a supported Python version (3.10 or later).

### 2. Download and install Evently

In a PythonAnywhere Bash console, clone this repository and install the backend packages. Replace the repository URL if you deploy a fork.

```bash
cd ~
git clone https://github.com/HRVargiya-2000s/hiren_vargiya_incubyte_oc_assessment.git evently
cd ~/evently
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Use the same Python version you selected when creating the web app if it is not `python3.13`. For a private repository, configure GitHub access on PythonAnywhere before cloning; do not put an access token in a saved command or commit it to Git.

### 3. Build the React frontend

Install Node.js in the Bash console with NVM, then build the frontend:

```bash
git clone --depth 1 https://github.com/nvm-sh/nvm.git ~/.nvm
source ~/.nvm/nvm.sh
nvm install 22
cd ~/evently/frontend
npm ci
npm run build
```

The compiled files are created in `frontend/dist`. The Flask app serves that build and the `/api` endpoints from the same site. PythonAnywhere documents this React and Flask setup in its [React deployment guide](https://help.pythonanywhere.com/pages/React/).

### 4. Configure the WSGI app and credentials

Open the WSGI configuration file linked from the PythonAnywhere **Web** tab. Replace `YOUR_USERNAME` with your PythonAnywhere username and set private credentials in this file:

```python
import os
import sys

project = "/home/YOUR_USERNAME/evently"
os.chdir(project)
if project not in sys.path:
    sys.path.insert(0, project)

os.environ["JWT_SECRET"] = "replace-with-a-long-random-secret"
os.environ["ADMIN_NAME"] = "Event Admin"
os.environ["ADMIN_EMAIL"] = "admin@example.com"
os.environ["ADMIN_PASSWORD"] = "choose-a-private-password"

from app import create_app
application = create_app()
```

Keep these values in the private PythonAnywhere WSGI file, not in the Git repository. Use a password of at least eight characters. The SQLite database is created at `~/evently/instance/evently.sqlite3` and persists in your account's home directory.

In the **Web** tab, set the virtualenv to `/home/YOUR_USERNAME/evently/.venv`, then click **Reload**. The React build, API, and SQLite database are now available through the single site URL shown in the Web tab. Register a regular account to book tickets, or sign in with the configured admin account to manage events.

### 5. Update the site later

In a Bash console, pull the latest code and rebuild the React app:

```bash
cd ~/evently
git pull
source .venv/bin/activate
pip install -r requirements.txt
source ~/.nvm/nvm.sh
cd frontend
npm ci
npm run build
```

Then click **Reload** in the **Web** tab. Sign in to PythonAnywhere before the free app's monthly expiry to renew it. Free accounts have limited storage and one web worker, so this deployment is intended for an assessment demo and light use.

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
