# Test report

Backend command: `py -m pytest -q`

Backend result: **33 passed**

Frontend command: `npm test`

Frontend result: **2 passed**

Frontend Vercel build: `VERCEL=1 npm run build` completed successfully with Vite 6.4.6 and wrote the site assets to `public/`.

The tests ran against temporary SQLite databases on Python 3.14.0. The frontend delivery tests cover serving the built app, React route fallback, unknown API paths, and custom database directory creation. `py -m compileall -q app tests index.py` also completed successfully.

The Python environment printed a compatibility warning from its preinstalled LangSmith/Pydantic v1 package on Python 3.14; it did not affect the test result.

The live deployment was not independently verified from this workspace because no Vercel URL was supplied. The frontend production build and Flask serving tests passed locally.
