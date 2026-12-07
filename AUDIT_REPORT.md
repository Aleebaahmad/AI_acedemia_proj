# AcademiaIQ Audit and Verification Report

## Scope

- Repository and Git state audited on 2026-12-08.
- Original proposal search covered workspace PDFs, DOCX, PPTX, Markdown, text, and requirements artifacts.
- No original AcademiaIQ proposal, FYP document, or formal requirements file was found.
- The 12 capability areas below are therefore provisional requirements derived from the implementation and the user's supplied requirements.

## Architecture

- Frontend: React 19, React Router, Vite 6, Tailwind CSS 4.
- Backend: FastAPI, Pydantic, SQLAlchemy 2, Uvicorn.
- Persistence: SQLite locally; PostgreSQL/Supabase-compatible SQLAlchemy configuration is supported.
- Authentication: PBKDF2-HMAC-SHA256 local passwords, HS256 local JWT, optional Supabase JWT/API verification.
- AI/NLP: deterministic TF-IDF cosine similarity, lexical Jaccard overlap, novelty/readiness heuristics, academic tone heuristics, document section detection.

## Requirements Traceability

| Requirement | Current implementation | Evidence | Status |
|---|---|---|---|
| User registration and authentication | Local registration/login with ownership-bearing JWT; optional Supabase verification | `backend/app/api/auth.py`, `backend/app/core/security.py` | Complete for local auth; Supabase setup external |
| Researcher dashboard | Authenticated aggregate metrics and recent projects | `backend/app/api/dashboard.py`, `frontend/src/pages/DashboardPage.jsx` | Implemented and verified |
| Project submission and management | Create, list, retrieve, update, reanalyze, delete | `backend/app/api/projects.py`, `frontend/src/pages/ProjectsPage.jsx` | Implemented |
| Research idea analysis | Quick analysis against saved/dataset corpus | `backend/app/api/analysis.py`, `frontend/src/pages/AnalyzePage.jsx` | Implemented |
| Novelty assessment | Methodology, specificity, lexical diversity, objective clarity, feasibility, corpus uniqueness | `backend/app/services/novelty_engine.py` | Implemented as heuristic; not scientifically validated |
| Duplication/similarity detection | Normalized TF-IDF 1-2 gram cosine and Jaccard blend | `backend/app/services/duplication_engine.py` | Implemented as lexical similarity, not plagiarism determination |
| Academic tone and clarity | Deterministic rigor, overclaim, vagueness, sentence metrics | `backend/app/services/sentiment_engine.py` | Implemented |
| Paper upload and analysis | PDF/TXT/Markdown extraction, section detection, keywords, overlap, clarity | `backend/app/api/papers.py`, `backend/app/services/paper_analyzer.py` | Implemented |
| Automated reports | Markdown and structured JSON generated from persisted data | `backend/app/api/reports.py`, `backend/app/services/report_generator.py` | Implemented |
| Feedback and interaction | Authenticated feedback CRUD-style submission/listing | `backend/app/api/feedback.py`, `frontend/src/pages/FeedbackPage.jsx` | Implemented |
| Database persistence | SQLAlchemy models and SQLite/PostgreSQL support | `backend/app/models/research.py`, `backend/app/database/session.py` | Implemented |
| Secure user-specific access | JWT dependency plus ownership filters on projects/papers/reports/feedback | `backend/app/core/security.py`, API route modules | Implemented for backend APIs |

## Verification Results

- Backend tests: 5 passed.
- Frontend production build: passed.
- Live backend: `127.0.0.1:8000` responded for root, health, docs, and OpenAPI.
- Vite proxy: `/health` returned FastAPI JSON on port 5173.
- Live browser: React application loaded; protected dashboard routes redirected unauthenticated users to login.
- Live integration: registration, project creation, project analysis, TXT paper upload, report generation, dashboard metrics, and project deletion passed.
- Smoke-test accounts and temporary files were removed from local data.

## Issues Fixed

- Enabled SQLite foreign-key enforcement.
- Added project-deletion integrity coverage for linked papers, feedback, and reports.
- Converted `requirements.txt` from UTF-16 to UTF-8.
- Removed Supabase URL and publishable key fields from the auth metadata response.
- Changed frontend API default behavior to same-origin/deployment-safe requests.
- Sanitized PDF parser exception responses.
- Added destructive-action confirmations.
- Added heuristic-result disclaimers.
- Prevented production startup with the bundled development JWT secret.
- Added objective clarity and feasibility dimensions to novelty analysis and reports.
- Added normalized tokenization and overlapping-text preprocessing to duplication analysis.

## Remaining Limitations

- The original proposal is missing, so proposal compliance cannot be proven against it.
- `dataset/` and `research/` contain no reference documents or dataset records.
- Supabase and production PostgreSQL credentials are not configured in this workspace.
- PKCE authorization-code callback exchange is not implemented.
- PDF extraction is text-only and cannot infer citations or academic meaning reliably.
- Scores are explainable heuristics, not validated plagiarism or scientific novelty measures.
- No external scholarly API integration is configured.
- There is no frontend test runner or lint script.
- Browser testing could verify the loaded routes and live integration, but did not complete a long authenticated browser form journey.

## Security Notes

- Never commit `.env`, database files, venv, node_modules, or generated dist output.
- Use a unique `APP_SECRET_KEY` outside development.
- Configure Supabase RLS and verify policies before using a public Supabase database.
- Backend ownership checks are the active multi-user security boundary in current local execution.
