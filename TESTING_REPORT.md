# AcademiaIQ Testing Report

## 2026-12-25 verification

- Backend suite: 7 tests passing.
- Frontend production build: passing.
- Backend compile-all: passing.
- Runtime: FastAPI health HTTP 200 and Vite application HTTP 200.
- Runtime integration: local registration creates `student`, project submission creates an analysed project, quick analysis returns threshold classification, and elevated role requests are rejected.

## Dependency verification

- The existing core backend environment is healthy and the updated suite passes.
- Optional ML dependency installation was attempted, but PyTorch download timed out on the network. The optional packages remain declared in `backend/requirements.txt`; model download and benchmark verification remain externally dependent.

## Automated Backend
- Command: `backend/.venv/Scripts/python.exe -m pytest -q`
- Result: `6 passed in 6.80s`
- Coverage includes health/docs/CORS, auth lifecycle, project/paper/report/feedback workflow, owner isolation, corpus overlap normalization, delete integrity, project update invalidation, and feedback analytics.
- Warning: Starlette/FastAPI TestClient deprecation warning reports use of `httpx2`; it is not a test failure.

## Frontend
- Command: `npm run build`
- Result: passed; Vite transformed 59 modules and produced `dist` assets.
- Authentication and Student Voice JSX were included in the final build.

## Live Servers
- FastAPI: `127.0.0.1:8000` started successfully.
- Vite: `127.0.0.1:5173` started successfully.
- `/health`: backend returned running, SQLite, Supabase not configured, corpus records 0.
- Vite proxy: `5173/health` returned the FastAPI health JSON.
- Frontend root: HTTP 200.
- OpenAPI: authentication, projects, analysis, papers, feedback, analytics, reports, and dashboard routes discovered.

## Live Integration
- Live registration/login and `/me` succeeded for a temporary local account.
- The temporary smoke account was removed from local SQLite afterward.
- Supabase external auth and RLS could not be verified because credentials were not configured.
- Browser screenshot/form automation was not available in the shared session.

## Browser GUI Verification
- Login rendered successfully at `http://127.0.0.1:5173/login`.
- Registration created a disposable browser account and redirected to `/dashboard`.
- Dashboard and project listing rendered successfully.
- A disposable project was created through the browser.
- Project deletion opened a styled modal naming the project and linked reports.
- Escape closed the modal without deletion.
- Confirmed deletion removed the project and displayed a success notification.
- The disposable browser account and project test data were removed from SQLite afterward.
- Native confirmation/alert/prompt search returned no matches in `frontend/src`.

## Remaining Verification
- Real academic corpus benchmark.
- Supabase login/recovery and RLS.
- Production PostgreSQL.
- PDF/image OCR and external scholarly retrieval.
- Frontend automated test runner and lint configuration.
