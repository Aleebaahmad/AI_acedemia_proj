# AcademiaIQ

AcademiaIQ is a React and FastAPI platform for FYP novelty, research duplication evidence, academic document analysis, and student feedback insights.

## Stack

- Frontend: React 19, Vite, Tailwind CSS 4
- Backend: Python, FastAPI, SQLAlchemy
- Database: SQLite locally; PostgreSQL/Supabase-compatible SQLAlchemy configuration
- Auth: local PBKDF2-HMAC-SHA256 passwords and optional Supabase Auth
- Similarity: TF-IDF 1-2 grams, cosine similarity, and lexical Jaccard overlap

## Run Locally

Backend:

```powershell
cd C:\AI_Acedemia_proj\backend
.\venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Frontend:

```powershell
cd C:\AI_Acedemia_proj\frontend
.\node_modules\.bin\vite.cmd --host 127.0.0.1 --port 5173
```

Open `http://127.0.0.1:5173` and API docs at `http://127.0.0.1:8000/docs`.

## Reference Corpus

No real academic corpus is included. To add reference records, place JSON or CSV files in `dataset/`. JSON may contain a `records` array or a top-level array. Supported record fields include `title`, `domain`, `abstract`, `problem_statement`, `methodology`, and `text`.

Until records exist, analyses must report no-reference-corpus status. Scores are explanatory heuristics, not confirmed originality or plagiarism determinations.

## Environment

Copy `backend/.env.example` to `backend/.env` and set a long random `APP_SECRET_KEY` in production. Configure Supabase URL, anon key, and JWT secret only when credentials are available. Do not commit secrets or database files.

## Confirmation and Permission GUI

Destructive actions use reusable React modals rather than native browser confirmation dialogs. Project deletion identifies linked report impact, stays open during deletion, and reports success or failure through shared notifications. Session expiry and logout use the same modal design system.

## Tests

```powershell
cd C:\AI_Acedemia_proj\backend
.\venv\Scripts\python.exe -m pytest -q

cd C:\AI_Acedemia_proj\frontend
npm run build
```

## Status Reports

See `AUDIT_REPORT.md`, `IMPLEMENTATION_REPORT.md`, `TESTING_REPORT.md`, and `PROPOSAL_TRACEABILITY_MATRIX.md`.
