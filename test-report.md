# Test report

Command: `py -m pytest -q`

Result: **27 passed**

The tests ran against temporary SQLite databases on Python 3.14.0. `py -m compileall -q app tests` also completed successfully.

The Python environment printed a compatibility warning from its preinstalled LangSmith/Pydantic v1 package on Python 3.14; it did not affect the test result.

The React build has not been run in this workspace because npm and pnpm could not reach or resolve packages from the configured registry. Run `npm install` and `npm run build` in `frontend/` in an environment with registry access before submission.
