# AcademiaIQ

AcademiaIQ is an integrated React + FastAPI academic AI platform for FYP proposal novelty and duplication detection, repository-wide batch overlap analysis, research paper review, and anonymised student voice analytics.

## Problem and objectives

Universities need review tools that compare proposals with existing work, explain overlap, support proposal revision, cluster repository-wide records, and detect sustained student concerns. AcademiaIQ provides:

- Student proposal submission and reanalysis
- Explainable duplication and novelty evidence
- Repository clustering and overlap hotspots
- PDF, TXT, and Markdown paper analysis
- English and Roman Urdu feedback classification
- Aspect and coordinator trend alerts
- Role-based backend access and account management
- Persistent reports and external research metadata ingestion

## Technology

- Frontend: React 19, React Router, Vite, Tailwind CSS
- Backend: FastAPI, Pydantic, SQLAlchemy, Uvicorn
- Database: SQLite locally; PostgreSQL/Supabase via `DATABASE_URL`
- Auth: local PBKDF2 passwords and HS256 JWT; optional Supabase auth verification
- Lexical AI: TF-IDF 1-2 grams, cosine similarity, lexical Jaccard overlap
- Optional semantic AI: sentence-transformers, FAISS, BERTopic/HDBSCAN/UMAP integrations
- External metadata: Semantic Scholar and DBLP
- Deployment: Docker, Docker Compose, GitHub Actions

## Architecture

```text
React/Vite
  -> FastAPI REST API
     -> SQLAlchemy models and SQLite/PostgreSQL
     -> shared corpus builder
     -> TF-IDF / optional semantic embedding services
     -> novelty, duplication, feedback, and batch engines
```

Both analysis modules use persisted repository data and shared corpus preprocessing. Large semantic models are loaded lazily and cached once. TF-IDF and transparent text heuristics remain the verified fallback path.

## Roles

Public registration always creates a `student`. Administrators can assign:

- `student`
- `supervisor`
- `coordinator`
- `administrator`

Role checks are enforced by FastAPI dependencies, not only hidden in React. Coordinator and administrator users can run batch analysis and view anonymised faculty feedback analytics.

## Local setup

### Backend

```powershell
cd C:\AI_Acedemia_proj\backend
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
copy .env.example .env
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Backend health: `http://127.0.0.1:8000/health`

API documentation: `http://127.0.0.1:8000/docs`

### Frontend

```powershell
cd C:\AI_Acedemia_proj\frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Open `http://127.0.0.1:5173`.

## Database configuration

By default, SQLite is stored in `backend/academia_iq.db`. Configure PostgreSQL or Supabase by setting:

```text
DATABASE_URL=postgresql://user:password@host:5432/database
SUPABASE_URL=https://project.supabase.co
SUPABASE_ANON_KEY=...
SUPABASE_JWT_SECRET=...
```

Never commit `.env` or database credentials. The SQLAlchemy/PostgreSQL configuration is implementation-ready; a live Supabase project, credentials, and RLS verification remain external configuration.

## Environment variables

See `backend/.env.example`. Important values include `APP_SECRET_KEY`, `DATABASE_URL`, `ALLOWED_ORIGINS`, `SEMANTIC_MODEL`, `REDIS_URL`, `SEMANTIC_SCHOLAR_API_KEY`, novelty thresholds, and negative-trend thresholds.

Production requires a strong secret because the bundled local secret is rejected when `APP_ENV=production`.

## Module 1

- Proposals are submitted and stored through `/api/v1/projects`.
- Analysis combines normalized title/abstract/problem/methodology text with TF-IDF corpus retrieval.
- Similarity returns ranked real matches, cosine/Jaccard evidence, and shared terms.
- Novelty uses configurable thresholds:
  - `N < 0.15`: Duplicate
  - `0.15 <= N <= 0.35`: Overlapping
  - `N > 0.35`: Novel
- Students can edit and re-run analysis.
- `/api/v1/analysis/batch` clusters all persisted proposals with TF-IDF + KMeans fallback and identifies overlap hotspots.
- Optional sentence-transformer, FAISS, and BERTopic/HDBSCAN/UMAP packages are integrated only as optional infrastructure and are not claimed as benchmark-verified.

## Module 2

Feedback supports general, supervisor, topic, workload, facilities, novelty, duplication, paper, and UI categories. The backend stores feedback, transparently applies sentiment/aspect text analysis, masks faculty identity in coordinator responses, and produces configurable negative-trend alerts. Roman Urdu terms are detected as lexical evidence; they are not claimed as validated multilingual model accuracy without a labelled corpus.

Coordinator APIs:

- `GET /api/v1/feedback/coordinator/analytics`
- `POST /api/v1/analysis/batch`

## External research

Semantic Scholar and DBLP metadata search are available through paper routes:

- `POST /api/v1/papers/external/search`
- `POST /api/v1/papers/external/import`

Imports are deduplicated by source and external ID and are added to the persisted comparison corpus. Respect provider rate limits. Missing abstract data remains clearly identified.

## Testing

```powershell
cd C:\AI_Acedemia_proj\backend
.\.venv\Scripts\python.exe -m pytest -q

cd C:\AI_Acedemia_proj\frontend
npm run build
```

The backend suite covers health, auth, RBAC, project/paper/report workflows, feedback, owner isolation, external import deduplication, and novelty threshold output.

## Docker

```powershell
docker compose up --build
```

Services:

- Frontend: `http://localhost:5173`
- Backend: `http://localhost:8000`
- Redis: `localhost:6379`

Set a real `APP_SECRET_KEY` and database URL before production use.

## Evaluation status

Reproducible labelled-data evaluation scripts and measured department performance cannot be claimed without labelled academic datasets. `dataset/` is a real ingestion location, not evidence of a benchmark dataset. Synthetic or no-corpus runs must not be reported as real model performance.

## Known limitations

- Live Supabase/Redis/PostgreSQL credentials are external dependencies.
- Sentence-transformer, FAISS, BERTopic, HDBSCAN, and XLM-R/BART/T5 model behaviour is not considered verified until models, data, and benchmark runs are available.
- Alert rules and category ratios are configurable in the backend.
- Scanned PDF text and OCR are not guaranteed.
- External provider metadata availability depends on network/API access.

## Repository structure

```text
backend/app/api          FastAPI routes
backend/app/core         configuration and security
backend/app/database     SQLAlchemy engine/session
backend/app/models       persistence models
backend/app/schemas      Pydantic contracts
backend/app/services     similarity, novelty, sentiment, reports, batch/semantic services
backend/tests            API integration tests
frontend/src/components  shared layout and UI
frontend/src/pages       role and feature screens
frontend/src/services    backend API client
dataset/                 real JSON/CSV reference corpus location
```
