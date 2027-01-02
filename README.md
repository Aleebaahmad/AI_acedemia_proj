# AcademiaIQ — Academic Research Intelligence Platform

AcademiaIQ is a unified **React + FastAPI** academic research platform designed with two distinct, light-theme workspaces powered by a single shared intelligence backend:

- **Student Portal** — *Discover. Develop. Improve.*
- **Faculty Portal** — *Evaluate. Monitor. Improve.*

Both portals operate on persisted database records, strict backend role-based access control (RBAC), explainable TF-IDF/lexical AI engines, and human-in-the-loop academic review governance.

## Key Capabilities

### Student Portal
1. **Overview** — Real student KPIs (submitted FYPs, pending reviews, approved projects, revisions, deadlines, reports, recent activities) with quick-action cards for the two core AI modules.
2. **My FYPs** — Full proposal CRUD, revision history snapshots, journey stepper (Submission → AI Analysis → Faculty Review → Approval → Development → Completion), faculty feedback, and report generation.
3. **FYP Novelty Checker** — Structured submission (title, abstract, problem statement, objectives, proposed solution, domain, methodology, keywords, department, academic year) returning novelty assessment, closest matches, common concepts, overlapping objectives, distinctive aspects, recommendations, and evidence limitations.
4. **Research Duplication Detector** — Two clearly separated modes:
   - **Option A — Assess a Research Idea:** compares against accessible corpus records plus live Semantic Scholar / DBLP scholarly search & import.
   - **Option B — Analyze a Research Document:** drag-and-drop upload for `.pdf`, `.docx`, `.txt`, and `.md` (up to 10 MB) with text extraction, section detection, preview excerpt, keyword extraction, overlap evidence, and honest AI-writing assessment availability notice.
5. **Previous FYP Repository** — Searchable repository filtered by title, domain, technology, academic year, and department (respecting access scope).
6. **Research Gap Explorer** — Highlights underexplored domains and documented limitations, explicitly labelled as *potential research directions*.
7. **AI Research Assistant** — Topic refinement, structured title suggestions, problem statement prompts, keyword recommendations, domain angles, and live Semantic Scholar / DBLP discovery (never fabricating citations).
8. **My Reports** — Persisted Markdown evaluation reports with inline preview and `.md` download.
9. **Student Voice** — Anonymous English and Roman Urdu feedback submissions. Private to the student; never exposed to supervisors or peers.
10. **Supervisor Requests & Student Invoices** — Integrated departmental workflows (supervisor / co-supervisor selection, HOD routing, invoice upload, email approval tokens, document downloads).
11. **Notifications, My Portfolio & Settings** — Real in-app notification bell, academic portfolio summary, and profile management.

### Faculty Portal
1. **Overview** — Real KPIs for assigned students (supervisors) or departmental scope (Coordinator/HOD/Admin), pending proposals, approvals count, trends, and alerts.
2. **Proposal Reviews** — Human-in-the-loop review workspace comparing student proposals alongside AI assessments. Decisions (`approved`, `revision_requested`, `rejected`, `commented`) are stored **separately** from AI snapshots.
3. **My Students & Project Progress** — Student roster restricted strictly to authorized supervision scope.
4. **Supervision Workspace** — Meeting notes, milestones, action items, revision tracking, and deadlines with automatic student notifications.
5. **Department Duplication Monitor** — TF-IDF + KMeans repository clustering, domain distribution, academic-year comparisons, repeated themes, and overlap hotspots (`coordinator`, `hod`, `administrator`).
6. **Research Analytics** — Live domain distribution, approval breakdown, year-wise activity, emerging/repeated topics, and underexplored areas.
7. **Student Voice Intelligence** — Aggregated sentiment, aspect-based breakdown, category distribution, and negative-trend alerts with a configurable **minimum aggregation threshold** (`FEEDBACK_MIN_AGGREGATION=3`) so individual comments stay hidden below threshold and account identifiers are never exposed.
8. **Invoice & Request Approvals** — Preserved approval panel for HODs and instructors to approve, reject with notes, or resend emails for Student Invoices, FYP Supervisor Requests, and Research Supervisor Requests.
9. **Decision History** — Audit log keeping human faculty decisions separate from original AI scores.
10. **Faculty Directory** — Searchable faculty directory showing designations, supervisor/co-supervisor eligibility, and areas of interest (email addresses visible to administrators only).
11. **Users, Roles & Faculty Verification (Admin)** — Approve/reject pending faculty access requests, manage user roles (`student`, `supervisor`, `co_supervisor`, `instructor`, `hod`, `coordinator`, `administrator`) with optional `secondary_roles`, and edit faculty directory email addresses.

## Technology Stack

- **Frontend:** React 19, React Router 7, Vite 6, Tailwind CSS v4 (custom academic light-theme tokens: `#F7F9FC`, `#FFFFFF`, `#193452`, `#376DB2`, `#268B80`, `#243247`, `#738196`, `#E4EAF1`)
- **Backend:** FastAPI, Pydantic v2, SQLAlchemy 2, Uvicorn
- **Database:** SQLite locally (`backend/academia_iq.db`) with idempotent additive migrations; PostgreSQL/Supabase ready via `DATABASE_URL`
- **Auth & Security:** PBKDF2-HMAC-SHA256 passwords, HS256 JWT, optional Supabase Auth, security headers, strict backend RBAC
- **AI / NLP Engines:** TF-IDF (1–2 gram) cosine similarity, Jaccard lexical overlap, explainable novelty/readiness scoring, PDF/DOCX/TXT/MD extraction (using `python-docx` when installed, with stdlib `zipfile`/`xml.etree.ElementTree` fallback), KMeans repository clustering, lexical aspect sentiment (English + Roman Urdu), Semantic Scholar & DBLP HTTP metadata search

## Authentication & Security Rules

1. **Student registration** (`POST /api/v1/auth/register`) always creates a `student` account and ignores any role elevation attempt.
2. **Faculty registration** (`POST /api/v1/auth/faculty-register`) creates an active `supervisor` or `co_supervisor` account immediately and auto-links a directory profile so students can discover and request supervision. Elevated departmental roles (`hod`, `coordinator`, `administrator`) **cannot** be self-assigned.
3. **Elevated faculty access requests** (`POST /api/v1/auth/faculty-request`) remain pending until approved by an administrator.
4. **Password recovery** (`POST /api/v1/auth/forgot-password`, `GET /api/v1/auth/reset-password/validate`, `POST /api/v1/auth/reset-password`) works for both Student and Faculty accounts using single-use, expiring, SHA-256 hashed tokens (`PASSWORD_RESET_TOKEN_EXPIRE_MINUTES=30`). Generic responses prevent account enumeration. Emails send over SMTP when configured, or print to the backend console in DEV mode.
5. Supervisors and co-supervisors can only access proposals, supervision requests, students, documents, and supervision notes explicitly assigned to them.
6. Cross-student private projects are isolated (`404` for unauthorized viewers); only approved public repository items (`is_public_repository=true`) are shared in corpus comparisons and repository search.
7. Student Voice coordinator analytics enforce `FEEDBACK_MIN_AGGREGATION` and strip all user/account identifiers.
8. Faculty directory email addresses are hidden from non-administrator accounts.

## Local Setup

### Backend
Install Python 3.13 (the version used by CI), then run these commands in
Windows PowerShell from the repository root:

```powershell
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

The virtual environment is created inside `backend\.venv`, and the dependency
install reads `backend\requirements.txt`. The environment-file command copies
the example only when `.env` does not already exist; edit `.env` for optional
integrations before starting the backend.

Optional seed scripts for local testing (safe to run multiple times):
```powershell
python -m app.seed_users
python -m app.seed_instructors
```

### Frontend
```powershell
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Open `http://127.0.0.1:5173` (frontend) and `http://127.0.0.1:8000/docs` (Swagger UI).

## Testing

### Backend Test Suite
```powershell
cd backend
.\.venv\Scripts\python.exe -m compileall -q app tests
.\.venv\Scripts\python.exe -m pytest -v
```

### Frontend Production Build
```powershell
cd frontend
npm run build
```

## Key API Routes

- **Auth & Verification:** `/api/v1/auth/config`, `/register`, `/faculty-register`, `/login`, `/me`, `/profile`, `/forgot-password`, `/reset-password/validate`, `/reset-password`, `/faculty-request`, `/faculty-requests`, `/users`, `/users/{id}/role`, `/faculty`, `/faculty/{id}/email`
- **Projects & Journey:** `/api/v1/projects`, `/{id}`, `/{id}/analyze`, `/{id}/revisions`, `/{id}/reviews`, `/{id}/updates`
- **AI Analysis:** `/api/v1/analysis/quick`, `/api/v1/analysis/batch`
- **Documents & External:** `/api/v1/papers`, `/upload`, `/external/search`, `/external/import`
- **Platform & Discovery:** `/api/v1/dashboard/summary`, `/repository`, `/repository/corpus-status`, `/research-gaps`, `/assistant/suggest`, `/portfolio`, `/notifications`, `/reports`, `/feedback`, `/feedback/analytics`, `/feedback/coordinator/analytics`
- **Faculty Portal:** `/api/v1/faculty/dashboard`, `/supervision-requests`, `/supervision-requests/{id}/decision`, `/proposals`, `/proposals/{id}/review`, `/proposals/{id}/progress`, `/students`, `/supervision/{project_id}/notes`, `/supervision/{project_id}/notes/{note_id}`, `/supervision/{project_id}/documents`, `/decision-history`, `/analytics`, `/directory`
- **Invoices & Approvals:** `/api/v1/invoices/*`, `/api/v1/approvals/*`, `/api/v1/supervisor-requests/*`

## Environment Variables & Limitations

See `backend/.env.example`. Key settings: `APP_ENV`, `APP_SECRET_KEY`, `DATABASE_URL`, `ALLOWED_ORIGINS`, `BOOTSTRAP_ADMIN_EMAIL`, `SUPABASE_*`, `SEMANTIC_SCHOLAR_API_KEY`, `FEEDBACK_MIN_AGGREGATION`, `ALERT_WINDOW_DAYS`, `NEGATIVE_TREND_MIN_COUNT`, `NEGATIVE_TREND_RATIO`, and `SMTP_*`.

**Known External Dependencies & Honest Limitations:**
- Similarity scores measure lexical/TF-IDF overlap only — never proof of plagiarism.
- A validated AI-writing/authorship detection model is **not configured**; the UI discloses this honestly rather than fabricating a score.
- Semantic Scholar and DBLP live queries require outbound network access (and optional API key for higher rate limits).
- SMTP outbound email requires configured `SMTP_*` credentials; otherwise the Student Invoice module logs approval links in DEV mode to the backend console.
- Supabase Auth & PostgreSQL/RLS require external Supabase project credentials.
- Roman Urdu sentiment detection uses transparent lexical rules rather than a fine-tuned benchmarked transformer model.
- Ranked live lexical retrieval returns up to 10 matches when the corpus permits.
