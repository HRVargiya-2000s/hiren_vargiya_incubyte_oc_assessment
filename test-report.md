# Test report

Backend command: `py -m pytest -q`

Backend result: **29 passed**

Frontend command: `npm test`

Frontend result: **2 passed**

Frontend production build: `npm run build` completed successfully with Vite 6.4.6 using the committed lockfile.

The tests ran against temporary SQLite databases on Python 3.14.0. `py -m compileall -q app tests` also completed successfully.

The Python environment printed a compatibility warning from its preinstalled LangSmith/Pydantic v1 package on Python 3.14; it did not affect the test result.
