# AcademiaIQ — Final Professional Project Audit Report

**Audit Date:** 2026-12-27  
**Repository:** `https://github.com/Aleebaahmad/AI_acedemia_proj`  
**Target Branch:** `main`  
**Stack:** React 19 + Vite 6 + Tailwind CSS v4 | FastAPI + Pydantic v2 + SQLAlchemy 2 | SQLite (PostgreSQL/Supabase-ready)

---

## 1. Problems Discovered & Root Causes

| # | Problem | Root Cause | Fix Implemented |
|---|---|---|---|
| 1 | **Faculty signup accepted details, then login returned "Invalid email or password"** | `/faculty-request` only inserted a pending row into `faculty_access_requests` without creating a `users` or `instructors` record (and no admin existed locally to approve pending rows). | Added `POST /api/v1/auth/faculty-register` and `/faculty-register` UI for standard `supervisor` and `co_supervisor` accounts with immediate login & auto-linked `Instructor` directory row. Elevated roles (`hod`, `coordinator`, `administrator`) remain blocked from self-assignment and require admin approval via `/faculty-request`. Added clear `403` message on login when both email AND password match a pending elevated request. |
| 2 | **Faculty & Student Forgot Password "Proceed" button was disabled / did nothing** | `ForgotPasswordPage` hardcoded `disabled={submitting \|\| !supabaseConfig?.enabled}` and `AuthContext.sendPasswordReset` threw an error unless Supabase was configured. No local password-reset token model or backend endpoint existed. | Added `PasswordResetToken` table (SHA-256 hashed, single-use, expiring tokens), `/api/v1/auth/forgot-password`, `/api/v1/auth/reset-password/validate`, `/api/v1/auth/reset-password`, `/reset-password` UI, and enabled the **Proceed** button across both local JWT and Supabase modes. Reuses existing SMTP helper (`invoice_service.send_email`), falling back to DEV console logging when SMTP credentials are absent. |
| 3 | **`supervisor` and `co_supervisor` accounts blocked from Approvals & Requests** | `invoice_service.ensure_approver` only allowed `("hod", "instructor")` and `ApprovalsPage.jsx` only allowed `hod` / `instructor`, locking out registered supervisors/co-supervisors. | Updated `ensure_approver` to support `supervisor`, `co_supervisor`, `hod`, `instructor`, `coordinator`, and `administrator` (auto-linking an `Instructor` record if missing). Updated `ApprovalsPage.jsx` to allow all faculty roles. |
| 4 | **Student-Faculty supervision workflow disconnected** | `SupervisorRequest` had no `project_id` column, did not prevent duplicate pending requests, did not auto-link `Project.supervisor_id` / `co_supervisor_id` on approval, and sent no in-app notifications. | Added nullable `project_id` FK with idempotent SQLite migration, duplicate pending-request protection (`409`), automatic `Project.supervisor_id` & `co_supervisor_id` assignment on approval, and notifications on submit/accept/reject. |
| 5 | **Incomplete Faculty Workspace & Student Progress Tracking** | Faculty lacked a dedicated incoming Supervision Requests page, couldn't inspect linked student documents (`PaperAnalysis`), couldn't mark student updates/milestones reviewed, and students couldn't submit progress updates or revision responses. | Added `GET /api/v1/faculty/supervision-requests`, `POST /api/v1/faculty/supervision-requests/{id}/decision`, `PATCH /api/v1/faculty/supervision/{project_id}/notes/{note_id}`, `GET /api/v1/faculty/supervision/{project_id}/documents`, `PATCH /api/v1/faculty/proposals/{project_id}/progress`, `POST /api/v1/projects/{project_id}/updates`, plus new **FacultyRequestsPage** (`/faculty/requests`), enriched **FacultyDashboardPage**, upgraded **SupervisionWorkspacePage**, and Student Progress Update form in **ProjectDetailPage**. |
| 6 | **CSS padding override & sidebar truncation** | Unlayered `.iq-input` / `.iq-btn-*` CSS rules in `index.css` overrode Tailwind v4 utilities (`pl-10`, `pr-16`, `py-1.5`, `w-44`), causing the search icon to overlap placeholder text in `RepositoryPage`. Narrow `w-64` sidebar truncated `"Research Duplication Detector"`. | Wrapped custom `.iq-*` classes inside `@layer components { ... }` in `frontend/src/index.css` and widened desktop sidebar to `lg:w-[272px]` with clean labels. |

---

## 2. Feature Verification Matrix

| Feature | Status | Notes |
|---|---|---|
| Faculty Signup (`supervisor` / `co_supervisor`) | **PASS** | Tested via pytest (`test_faculty_signup_login_and_role_restriction`) & live OpenAPI check; auto-links `Instructor` profile and blocks elevated roles. |
| Faculty Login & Session Persistence | **PASS** | PBKDF2-HMAC-SHA256 verification, HS256 JWT, role-aware redirect to `/faculty/dashboard`, protected routes enforced. |
| Student Signup & Login | **PASS** | Public registration forces `student` role; duplicate email returns `409`; wrong password returns `401`. |
| Forgot Password & Proceed Button (Student & Faculty) | **PASS** | Proceed button enabled and submits to `/api/v1/auth/forgot-password`; generic response prevents email enumeration; DEV console reset link verified live. |
| Reset Token Validation, Expiry, Single-Use & Password Update | **PASS** | Tested valid token, invalid token, expired token, reused token, old password rejection, and new password login. |
| SMTP Email Delivery | **PARTIAL** | Complete SMTP code path reused (`SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`). No SMTP credentials are set in this local environment, so emails safely print in DEV mode to the backend console. Live inbox delivery requires configuring `SMTP_*` in `backend/.env`. |
| Faculty Overview Dashboard | **PASS** | Real DB metrics: Supervised Students, Pending Requests, Accepted Requests, Active Projects, Awaiting Review, Approved Proposals, Avg Progress, Deadlines, Trends, Alerts, Recent Activity. |
| Faculty Supervision Requests (Accept / Reject) | **PASS** | Full request queue with linked project details, duplicate prevention (`409`), cross-faculty isolation (`403`), required rejection note, and notifications. |
| Student-Faculty Project Linking & Assignment | **PASS** | Accepting a request automatically sets `Project.supervisor_id` (and `co_supervisor_id` when selected). |
| Student Progress Updates & Faculty Tracking | **PASS** | Students post updates/submissions/revision responses; faculty view linked documents, mark items `reviewed`/`completed`, update progress % and lifecycle status, and notify students. |
| Novelty Detection & Duplication Detection | **PASS** | Existing TF-IDF/Jaccard engines, PDF/DOCX/TXT/MD upload extraction, external Semantic Scholar/DBLP search & import preserved and tested. |
| Student Voice (Anonymous + Privacy Threshold) | **PASS** | English & Roman Urdu lexical sentiment, `FEEDBACK_MIN_AGGREGATION=3` enforced, zero user identifiers leaked. |
| Security & RBAC Isolation | **PASS** | Verified student cannot hit faculty/admin routes (`403`), faculty cannot self-assign `hod`/`coordinator`/`administrator` (`422`), unassigned faculty cannot view/review/decide another faculty's students/requests (`403`/`404`). |
| Student Invoices & Approvals Integration | **PASS** | Existing friend-contributed workflows preserved; approvals now also work cleanly for `supervisor` and `co_supervisor` roles. |
| Frontend Production Build | **PASS** | `vite build` succeeds cleanly (81 modules, zero errors). |
| External Supabase Auth / PostgreSQL RLS | **PARTIAL** | Integration-ready via env variables; live external Supabase project credentials are not configured in this workspace. |

---

## 3. Automated Test & Build Results

- **Python Bytecode Compilation:** `python -m compileall -q app tests` — **PASS**
- **Backend Pytest Suite:** `python -m pytest -v` — **19 passed, 0 failed** (covering `test_api.py`, `test_platform_rbac.py`, and new `test_auth_and_supervision.py`)
- **Database Additive Migration:** Verified idempotent creation of `password_reset_tokens` and `supervisor_requests.project_id` on local `backend/academia_iq.db` without losing existing rows.
- **Frontend Production Build:** `npm run build` — **PASS** (`dist/assets/index-Bd4HD23V.css` 39.49 kB, `dist/assets/index-CNmpa2YO.js` 522.89 kB)
- **Live OpenAPI & DEV-Mode Password Reset Probe (port 8001):** Verified all new endpoints live and confirmed DEV-mode reset email logged cleanly to backend console without exposing token in API response.

---

## 4. Environment Variables & External Dependencies

See `backend/.env.example` and `frontend/.env.example`.

Required for **real outbound email delivery** (create `backend/.env` — never commit):
```env
FRONTEND_URL=http://localhost:5173
PASSWORD_RESET_TOKEN_EXPIRE_MINUTES=30
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@example.com
SMTP_PASSWORD=your-app-password
SMTP_FROM=your-email@example.com
```

Optional external integrations:
- `DATABASE_URL` (PostgreSQL / Supabase connection URI)
- `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_JWT_SECRET`
- `SEMANTIC_SCHOLAR_API_KEY` (higher rate limits for live scholarly discovery)
- `REDIS_URL`

---

## 5. Remaining Limitations & Important Notes

1. **Port 8000 Restart Needed:** During this audit, an older background `uvicorn` process held port `8000` without `--reload`. Restarting the backend server (`python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload`) is required so port `8000` serves the new endpoints.
2. **Existing Pending Faculty Rows:** The local SQLite database still contains earlier pending rows in `faculty_access_requests` (`tf834239@gmail.com` and `elsanna640@gmail.com`). These were left untouched for data safety. Those faculty members can either register directly via **Faculty Registration** (`/faculty-register`) or be approved by an administrator.
3. **SMTP Credentials:** Outbound email delivery cannot be verified against a real inbox without valid `SMTP_*` credentials configured locally.
4. **AI-Writing Classifier:** A validated AI-authorship detection model is intentionally not configured; the UI discloses this honestly rather than fabricating scores.

---

## 6. How to Run Locally

```powershell
# Backend
cd backend
.\.venv\Scripts\Activate.ps1
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

# Frontend (new terminal)
cd frontend
npm run dev
```
Open `http://localhost:5173` (UI) and `http://127.0.0.1:8000/docs` (API docs).
