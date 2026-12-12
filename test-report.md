# Test report

Backend command: `py -m pytest -q`

Backend result: **36 passed**

Frontend command: `npm test` (run from `frontend/`)

Frontend result: **5 passed**

Frontend build: `npm run build` completed successfully with Vite 6.4.6 and wrote the Vite service assets to `frontend/dist/`.

The backend tests ran against temporary SQLite databases on Python 3.14.0. Tests cover frontend delivery, Vercel service names and route order, unknown API paths, and custom database directory creation. Frontend tests cover event sorting, booking filters, available-seat quantity limits, ticket totals, and theme preference validation. `py -m compileall -q app tests index.py` also completed successfully.

The Python environment printed a compatibility warning from its preinstalled LangSmith/Pydantic v1 package on Python 3.14; it did not affect the test result.

The live deployment was not independently verified from this workspace because no Vercel URL was supplied. `vercel dev --local` was not run because the Vercel CLI is not installed in this workspace.
