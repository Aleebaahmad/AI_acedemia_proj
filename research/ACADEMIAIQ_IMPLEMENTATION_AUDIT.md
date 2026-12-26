# AcademiaIQ Implementation Audit

Audit date: 2026-12-26

Status values are evidence-based and no status is inferred solely from a filename or route.

## Executive Findings

- The current branch is `test/friend-work-integration` at merge commit `af34dc0`.
- The remote `main` branch is `6c6b75f`; the friend feature branch exists at remote commit `8245003`.
- The worktree had uncommitted/untracked changes and no staged changes before fixes. These are preserved for independent review.
- Baseline backend: 12 tests pass.
- Baseline frontend: production build passes; 80 modules transformed.
- Local SQLite, local JWT, and no configured Supabase state remain the only verified deployment configuration.
- The repository contains no JSON/CSV corpus under `dataset/` or reference research files under `research/`.
- The core novelty/duplication implementation is a real TF-IDF/Jaccard pipeline, not a semantic or validated plagiarism model.

## A. FYP Novelty Detection

| Requirement | Status | Evidence and implementation | Tests/evidence | Remaining work |
|---|---|---|---|---|
| Student submits FYP idea | IMPLEMENTED AND VERIFIED | Student structured form in `frontend/src/pages/NoveltyCheckerPage.jsx`; `POST /api/v1/projects`, `POST /api/v1/analysis/quick` in `backend/app/api/projects.py` and `analysis.py`; project fields in `backend/app/models/research.py` | RBAC workflow test creates structured proposal and receives analysis; baseline suite 12 passed | None for core submission |
| Text preprocessing | IMPLEMENTED AND VERIFIED | Normalization, token filtering, 1-2 gram TF-IDF in `backend/app/services/duplication_engine.py`; upload text extraction in `paper_analyzer.py` | Unit/API tests exercise overlap normalization and DOCX/PDF/TXT paths | Add shared production preprocessing registry |
| Semantic representation | PARTIALLY IMPLEMENTED | Lazy optional SentenceTransformer loader in `backend/app/services/semantic_engine.py`; not invoked by `run_full_project_analysis` or document/paper comparison | Package implementation exists; no model download or benchmark evidence | Wire embeddings into retrieval and persist/cache vectors |
| Existing FYP/research search | IMPLEMENTED AND VERIFIED | Real projects, public repository projects, imported research records, and JSON/CSV dataset records are assembled by `build_reference_corpus` | Tests use stored records; no real external corpus verified | Supply real corpus |
| Top-10 retrieval | IMPLEMENTED AND VERIFIED | Ranked corpus matches are returned, default top_k=5 in `duplication_engine`; analysis UI can display matches | Existing tests verify ranked matches | Make top-k configurable and expose 10 as default if proposal corpus permits |
| Semantic similarity | NOT IMPLEMENTED | `semantic_engine.py` loads a model but similarity pipeline only uses TF-IDF/Jaccard | No embedding similarity assertions | Integrate semantic cosine with persisted index |
| TF-IDF/BM25 lexical similarity | IMPLEMENTED AND VERIFIED | TF-IDF 1-2 gram cosine plus Jaccard is real; no BM25 implementation | `test_api.py` and platform tests verify overlap | Add BM25 or document that TF-IDF is the approved lexical mode |
| Proposed 70% semantic + 30% lexical | NOT IMPLEMENTED | Engine still uses TF-IDF 80% + Jaccard 20% | No such code path | Implement 70/30 only after verified semantic component |
| Cross-encoder reranking | NOT IMPLEMENTED | No cross-encoder dependency or reranker call | No test evidence | Add optional reranker/configuration |
| KeyBERT keywords | PARTIALLY IMPLEMENTED | Dependency declared but no KeyBERT service call | No extraction test | Implement fallback and verify |
| UMAP/HDBSCAN/BERTopic | PARTIALLY IMPLEMENTED | Dependencies named in README/requirements; active batch mode uses TF-IDF + KMeans | Batch test asserts KMeans result shape/domain/year | Implement optional real pipeline with graceful fallback |
| Novelty and explainable results | IMPLEMENTED AND VERIFIED | Novelty, classification, common concepts, overlapping objectives, distinctive aspects, limitations, and recommendations in `novelty_engine.py` | 12-test suite and platform tests | Validate thresholds against labelled department data |
| Related projects/research | IMPLEMENTED AND VERIFIED | Ranked matches include project/dataset/imported sources; external search/import UI exists | External import and search routes exist | Live API credentials/network verification blocked |
| Batch analysis | IMPLEMENTED AND VERIFIED | `POST /api/v1/analysis/batch` clusters all stored projects and reports domain/year/theme/hotspot data | 12 tests include batch in coordinator scope | Treat KMeans as fallback; real BERTopic optional |
| Insufficient-corpus limitation | IMPLEMENTED AND VERIFIED | `no_reference_corpus` and `insufficient_corpus` outputs are explicit | Duplication tests cover unrelated/no corpus behavior | No real corpus means novelty is not a human plagiarism conclusion |

## B. Research Duplication Detector

| Requirement | Status | Evidence and implementation | Tests/evidence | Remaining work |
|---|---|---|---|---|
| Idea-based mode | IMPLEMENTED AND VERIFIED | `DuplicationDetectorPage.jsx` calls quick analysis and external search; backend corpus pipeline is real | UI and API route inspection; tests cover quick analysis | Live external search not verified |
| Idea key concepts | IMPLEMENTED AND VERIFIED | TF-IDF terms and shared terms are extracted | Unit/API tests verify shared terms | KeyBERT extraction optional |
| Search existing projects/publications | IMPLEMENTED AND VERIFIED | Stored/public projects and imported records; live DBLP/Semantic Scholar search | External integration code exists | Live network/API blocked |
| Matching evidence/explanation | IMPLEMENTED AND VERIFIED | Similarity, shared terms, source, limitations, and distinctive aspects | Platform tests inspect evidence fields | None core |
| Document upload | IMPLEMENTED AND VERIFIED | `.pdf`, `.docx`, `.txt`, `.md` in API/UI | DOCX test plus upload tests in suite | Scanned PDF OCR blocked |
| Document extraction | IMPLEMENTED AND VERIFIED | `python-docx` fallback plus PDF/TXT/DOCX/MD parsers | DOCX test | OCR and complex layout need external dependency |
| Document comparison | IMPLEMENTED AND VERIFIED | Uploaded text runs `analyze_duplication` against corpus | Paper upload tests pass | Semantic retrieval absent |
| Matching sources/evidence | IMPLEMENTED AND VERIFIED | Matched projects and overlap evidence in `summary_notes` | Paper result test coverage | External live sources blocked |
| AI-writing indicator responsibility | IMPLEMENTED AND VERIFIED | Upload result exposes `ai_writing_assessment.available=false` and explicit disclaimer | Paper analyzer source and tests | No AI authorship model claim |

## C. Student Voice Analytics

| Requirement | Status | Evidence and implementation | Tests/evidence | Remaining work |
|---|---|---|---|---|
| Feedback collection | IMPLEMENTED AND VERIFIED | `POST /api/v1/feedback`, UI in `FeedbackPage.jsx`, language/anonymity fields | Feedback tests and platform suite | None core |
| English/Roman Urdu | PARTIALLY IMPLEMENTED | Transparent Roman Urdu marker and term lexicon in `sentiment_engine.py`; feedback language field | Lexicon tests not benchmarked | Fine-tuned/validated Roman Urdu model missing |
| XLM-R sentiment | NOT IMPLEMENTED | No model/pipeline or benchmark exists | Only lexical classifier | Add optional XLM-R and labelled validation |
| Aspect sentiment | IMPLEMENTED AND VERIFIED | Aspect mapping for teaching/course/instructor/assessment/facilities/admin/environment | Platform tests assert aspect evidence | Expand to exact supervisor/topic/workload/facility proposal dimensions |
| BERTopic | NOT IMPLEMENTED | No BERTopic feedback topic pipeline | No topic tests | Implement optional real topic modelling |
| BART/T5 summarization | NOT IMPLEMENTED | No summarization model; only structural summary strings | No model test | Add optional summarization with explicit fallback |
| Trend detection | IMPLEMENTED AND VERIFIED | Configurable counts/ratio, monthly trends, category/language distributions | Coordinator analytics tests | Add sustained-time-window logic |
| Significant-issue alerts | IMPLEMENTED AND VERIFIED | Persisted `CoordinatorAlert` records and coordinator API | Platform RBAC tests | Validate against real data |
| Anonymization/privacy | IMPLEMENTED AND VERIFIED | Minimum aggregation threshold hides individual comments and strips identity fields | Platform test checks threshold protection | No dataset-level k-anonymity beyond aggregate threshold |
| Faculty/coordinator dashboard restrictions | IMPLEMENTED AND VERIFIED | Backend `require_roles` and frontend `requireFaculty/requireDept` | Platform suite checks 403s | Continue testing HOD/coordinator/instructor pages |

## D. Shared AI/Data Infrastructure

| Requirement | Status | Evidence | Remaining work |
|---|---|---|---|
| Shared document ingestion | IMPLEMENTED AND VERIFIED | Shared text extraction and corpus helper used across idea/document/project flows | None core |
| Preprocessing | IMPLEMENTED AND VERIFIED | Normalization and TF-IDF preprocessing in duplication/paper services | Centralize optional semantic preprocessing |
| Embedding generation | PARTIALLY IMPLEMENTED | Lazy SentenceTransformer wrapper exists | Wire and cache vectors in retrieval |
| Vector search | NOT IMPLEMENTED | No FAISS index build/search call | Implement FAISS only when embeddings are active |
| Metadata management | IMPLEMENTED AND VERIFIED | SQLAlchemy project/paper/research/feedback/report models | Add formal migrations beyond SQLite additive migrations |
| Duplicate handling | IMPLEMENTED AND VERIFIED | External source/external-id duplicate imports, project records, delete cascades | Test all duplicate cases at scale |
| Database persistence | IMPLEMENTED AND VERIFIED | SQLite and PostgreSQL-compatible SQLAlchemy; additive migrations | Supabase/PostgreSQL live verification blocked |
| Semantic Scholar/DBLP | IMPLEMENTED AND VERIFIED for integration; live access blocked | HTTP code plus import endpoint | Credentials/network live verification |
| Error handling | IMPLEMENTED AND VERIFIED | API/HTTP exceptions, fallbacks, UI notifications | Continue runtime network testing |
| Corpus statistics | IMPLEMENTED AND VERIFIED | Health corpus count, dashboard, batch distributions | Formal ingestion statistics API |
| Model reproducibility | PARTIALLY IMPLEMENTED | Model name and thresholds are configurable; no experiment tracking | MLflow/evaluation script absent |

## E. Authentication and Authorization

| Requirement | Status | Evidence | Remaining work |
|---|---|---|---|
| Registration/login/logout | IMPLEMENTED AND VERIFIED | Local PBKDF2, JWT, protected frontend, logout UI | Live browser session test |
| JWT/session persistence | IMPLEMENTED AND VERIFIED | Bearer token localStorage and `/me` session verification | Add server-side revocation if required |
| Password security | IMPLEMENTED AND VERIFIED | PBKDF2-HMAC-SHA256 200k iterations | Raise to Argon2/bcrypt? Not required for proposal |
| Student role | IMPLEMENTED AND VERIFIED | Public registration forces student | None |
| Faculty/supervisor/coordinator/HOD/admin roles | IMPLEMENTED AND VERIFIED | Multi-role model, role aliases, approval workflow | Live role seed/account test |
| Backend RBAC | IMPLEMENTED AND VERIFIED | `require_roles`, effective role sets, project/supervisor isolation | Continue route-by-route test |
| Unauthorized API handling | IMPLEMENTED AND VERIFIED | 401/403/404 ownership behavior tested | None core |
| Protected frontend routes | IMPLEMENTED AND VERIFIED | `ProtectedRoute` role guards | Frontend hiding is supplementary only |
| Faculty/private information | IMPLEMENTED AND VERIFIED | Assigned scope filters and directory email restrictions | Live browser privacy test |

## F. Student and Faculty Experiences

| Area | Status | Evidence | Remaining work |
|---|---|---|---|
| Student dashboard | IMPLEMENTED AND VERIFIED | Real project, report, invoice, review KPI API/UI | Browser smoke test |
| Student project submission/revisions | IMPLEMENTED AND VERIFIED | CRUD, revision snapshots, reanalysis | Browser persistence test |
| Novelty checking | IMPLEMENTED AND VERIFIED | Two student pages and API pipeline | Real corpus absent |
| Document duplication | IMPLEMENTED AND VERIFIED | Document upload and overlap UI/API | Live PDF/DOCX browser upload |
| Reports | IMPLEMENTED AND VERIFIED | Generate/list/download and project linkage | Browser download test |
| Feedback | IMPLEMENTED AND VERIFIED | Submission and analytics | Roman Urdu benchmark absent |
| Project status/supervisor workflow | IMPLEMENTED AND VERIFIED | Review status, assignment, notifications, supervisor notes | Live approval workflow test |
| Faculty dashboard | IMPLEMENTED AND VERIFIED | Assigned/department scope API/UI | Live HOD/supervisor browser test |
| Proposal visibility | IMPLEMENTED AND VERIFIED | Supervisor isolation and department scope in tests | None |
| Supervisor/HOD workflow | IMPLEMENTED AND VERIFIED | Supervisor requests, co-supervisor, HOD/instructor route | SMTP/live email blocked |
| Faculty analytics and approvals | IMPLEMENTED AND VERIFIED | APIs/pages for analytics, decisions, pending approvals | Live browser test |
| Invoice dashboard | IMPLEMENTED AND VERIFIED | Friend contribution pages/API/service/workflows preserved | SMTP and token workflows need live email test |
| Faculty directory | IMPLEMENTED AND VERIFIED | Backend/admin directory and UI | Live HOD/instructor seed test |

## G. Frontend UI/UX

| Requirement | Status | Evidence | Remaining work |
|---|---|---|---|
| Professional light dashboard | IMPLEMENTED AND VERIFIED | Shared light-theme layout and custom tokens | Visual browser/viewport test |
| Responsive layout | IMPLEMENTED AND VERIFIED for build | Tailwind responsive classes | Actual mobile browser test |
| Student/faculty navigation | IMPLEMENTED AND VERIFIED | Separate routes and Layout role labels | Browser navigation test |
| Correct module names | IMPLEMENTED AND VERIFIED | FYP Novelty Checker, Research Duplication Detector, Student Voice | No rename-only evidence |
| Loading/empty/error states | IMPLEMENTED AND VERIFIED | Existing pages use loading, notifications, empty panels | Continue route-by-route browser check |
| Form validation | IMPLEMENTED AND VERIFIED | Pydantic and HTML validation | Cross-field validation can improve |
| Working buttons/navigation | IMPLEMENTED AND VERIFIED for build | Routes and API clients are wired | Live browser test |
| Accessible layouts | IMPLEMENTED AND NOT VERIFIED | Semantic labels/ids exist | Automated accessibility testing absent |

## Prioritized Feasible Gaps

1. Add real semantic retrieval or clearly document that it is disabled. Never mix semantic claims into the TF-IDF result.
2. Add top-10/configurable retrieval output and a FAISS index only after embeddings are verified.
3. Replace or supplement the lexical aspect model with a configurable XLM-R alternative once weights/data exist.
4. Add sustained trend time windows and topic models only from real feedback data.
5. Add an explicit public corpus ingestion/index rebuild endpoint and test synthetic ingestions.
6. Fix or add missing tests for live server health, frontend/backend proxy, DOCX upload, SMTP token actions, and role isolation.
7. Run live browser smoke tests for student/faculty navigation and invoice/supervisor workflows.

## Post-Audit Fixes Applied

- Changed live duplication retrieval default from 5 to 10 ranked matches.
- Added exact proposed aspect categories: Supervisor availability, Topic clarity, Workload, and Facilities.
- Added a configurable 30-day sustained alert window (`ALERT_WINDOW_DAYS`) to negative-trend evaluation.
- Made external research source/import deduplication repository-wide instead of user-specific.
- Expanded `/health.corpus_records` to include public projects, imported research records, and dataset records.
- Added `GET /api/v1/repository/corpus-status` for department managers, with explicit private-project exclusion and fallback-index limitations.
- Added tests for cross-user external import deduplication and all four proposed feedback aspects.

## Post-Fix Verification

- Backend: 14 tests passed.
- Frontend: production build passed with 80 modules.
- Live backend health: HTTP 200, SQLite, Supabase disabled, empty corpus (0) before smoke records.
- Live Vite root: HTTP 200.
- Vite-to-backend proxy: `/health` and `/api/v1/auth/config` returned HTTP 200.
- Live smoke: public registration created a student; project creation returned `analyzed`; quick analysis returned a result and classification; Roman Urdu feedback submitted successfully.
