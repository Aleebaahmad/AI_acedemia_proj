# AcademiaIQ Implementation Report

## Bug Fixes
- Scoped saved-project corpus records by authenticated owner, preserving public dataset JSON/CSV as reference-only records.
- Invalidated stale project analysis fields on updates.
- Fixed novelty objective and feasibility formula precedence.
- Replaced pre-buffered paper uploads with type validation, content-length rejection, and bounded reads.
- Removed unsafe Supabase-to-local account merging by email.
- Added security response headers and 401 session clearing.

## Authentication and Permissions
- Local registration/login, JWT validation, protected routes, ownership checks, and role fields remain active.
- Added password visibility controls, forgot-password UI, Supabase recovery/reset callback, logout confirmation, loading, and error states.
- Local password recovery is blocked until a supported mail/recovery backend is configured rather than claiming success.
- Supabase RLS and external credentials remain external configuration dependencies.

## AI/ML
- Shared TF-IDF 1-2 gram, Jaccard, and hybrid matching implementation is used by novelty and document analysis.
- Novelty scoring combines corpus uniqueness, methodology readiness, and specificity with explicit evidence fields.
- Document upload supports PDF, TXT, and Markdown extraction.
- Student Voice feedback analytics now provide sentiment distribution, aspect sentiment, and insufficient-data handling from actual submitted feedback.
- Detected Roman Urdu or other multilingual terms are labelled; full multilingual understanding is not claimed.

## Dataset Pipeline
- Dataset JSON/CSV ingestion is implemented.
- Empty dataset behavior returns zero similarity/corpus comparisons and clear no-corpus notes.
- Real FAISS, embeddings, PDF OCR, external scholarly APIs, and Redis/Docker are not implemented.

## GUI and Permission Interface
- Added reusable `ConfirmationModal`, `DeleteConfirmationModal`, `PermissionModal`, `AccessDeniedModal`, `SessionExpiredModal`, `LoadingDialog`, `SuccessNotification`, and `ErrorNotification` components.
- Removed native `window.confirm`, `window.alert`, and `window.prompt` usage from React source.
- Project, paper, and report deletion wait for API confirmation and show success/failure notifications.
- Session-expired 401 events clear tokens and render a dedicated modal.
- Logout confirmation uses the shared modal design system.

## UI/UX
- Feedback page now includes actual sentiment/aspect panels.
- Protected-route loading and expired-session behavior are explicit.
- Logout confirmation is modal-based.
- Existing application navigation and responsive layout remain preserved.
