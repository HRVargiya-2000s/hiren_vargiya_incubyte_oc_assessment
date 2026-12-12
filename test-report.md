# Test report

Backend command: `py -m pytest -q`

Backend result: **32 passed**

Frontend command: `npm test`

Frontend result: **2 passed**

Frontend production build: `npm run build` completed successfully with Vite 6.4.6 using the committed lockfile.

The tests ran against temporary SQLite databases on Python 3.14.0. The additional frontend delivery tests cover serving the built app, React route fallback, and unknown API paths. `py -m compileall -q app tests` also completed successfully.

The Python environment printed a compatibility warning from its preinstalled LangSmith/Pydantic v1 package on Python 3.14; it did not affect the test result.

The Docker image was not built in this workspace because Docker is not installed. The frontend production build and Flask serving tests passed locally.
