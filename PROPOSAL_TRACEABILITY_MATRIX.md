# AcademiaIQ Proposal Traceability Matrix

## Final implementation status update

| Area | Status |
|---|---|
| Proposal submission and revision | Implemented and API-tested |
| Configurable duplicate/overlap/novel thresholds | Implemented and verified in API output |
| Ranked real-corpus similarity | Implemented with TF-IDF; semantic/FAISS optional |
| Batch repository clustering | Implemented with TF-IDF/KMeans fallback |
| Student voice collection | Implemented |
| English/Roman Urdu lexical support | Partially implemented; model benchmark blocked by dataset |
| Aspect and negative-trend alerts | Implemented |
| Role assignment and backend permission guards | Implemented |
| External scholarly search/import | Implemented; live metadata requires network/API availability |
| Docker and CI | Implemented |
| PostgreSQL/Supabase/Redis | Local-ready with external credentials/config required |
| Labelled model evaluation | Script implemented; real benchmark blocked by labelled department data |

The original proposal document was not present in the repository, so this matrix uses the supplied proposal requirements and existing implementation.

| Requirement | Existing implementation | Status | Missing/blocked component | Verification |
|---|---|---|---|---|
| Local and Supabase authentication | JWT, Supabase callback/config helpers, protected routes | Partially tested | Supabase credentials/RLS, PKCE callback confirmation | 6 backend tests; live local auth |
| Role-based authorization | User role field and backend ownership checks | Partial | Admin role endpoints and permission policy UI | Backend ownership tests |
| Custom confirmation/permission GUI | Reusable confirmation, access, session, notification, and loading components | Implemented and browser-tested | Permission request backend workflows | No native confirmation calls; browser delete test |
| Shared novelty/duplication engine | TF-IDF and Jaccard shared corpus pipeline | Implemented | FAISS embeddings and external validation | Unit/API tests |
| Novelty evidence | Transparent structural and corpus scores | Implemented and partially tested | Scientifically validated thresholds | FastAPI tests |
| Duplication evidence | Ranked cosine/Jaccard matches and disclaimers | Implemented and partially tested | Confirmed plagiarism semantics | Unit/API tests |
| Dataset JSON/CSV ingestion | Local loader | Implemented | Real dataset, metadata UI, ingestion API | No real corpus configured |
| PDF/TXT/MD extraction | pypdf plus text decoders | Implemented and partially tested | OCR for scanned documents | TXT/PDF unit coverage needed |
| FAISS indexing | Not implemented | Blocked/partial | FAISS vectors and persisted index | Dependency not needed for current corpus mode |
| Student sentiment | Deterministic feedback classifier | Implemented | ML model calibration | Feedback analytics test |
| Aspect sentiment | Keyword aspect mapping | Implemented | Robust multilingual aspect model | Feedback API test |
| Roman Urdu/multilingual | Basic marker detection and lexicons | Partial | Multilingual/Urdu model | No benchmark dataset |
| Topic discovery | Not implemented | Partial | BERTopic or justified alternative | External/model dependency |
| Summarization | Academic quality observations | Partial | Feedback summarization model | No dedicated model |
| Alerts | Basic critical recurring concern flag | Partial | Cross-feedback threshold and alert history | Empty-data guard |
| Analytics dashboard | Sentiment/aspect data from feedback | Implemented partially | Trend charts/topic charts | Live build |
| PostgreSQL/Supabase | SQLAlchemy and Supabase schema | Partially configured | External credentials/RLS verification | SQLite live test |
| Redis/background tasks | Not implemented | Not implemented | Redis/Docker worker design | No deployment need in current single-process mode |
| Docker | Not implemented | Not implemented | Container and deployment config | External deployment requirement |
| MLflow | Not implemented | Not implemented | Experiment tracking | External tooling not necessary for heuristics |
