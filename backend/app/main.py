"""FastAPI application entrypoint for AcademiaIQ."""

from contextlib import asynccontextmanager
import logging

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy.orm import Session

from app.api.analysis import router as analysis_router
from app.api.approvals import router as approvals_router
from app.api.auth import router as auth_router
from app.api.dashboard import router as dashboard_router
from app.api.feedback import router as feedback_router
from app.api.invoices import router as invoices_router
from app.api.papers import router as papers_router
from app.api.platform import router as platform_router
from app.api.projects import router as projects_router
from app.api.reports import router as reports_router
from app.api.research_requests import router as research_requests_router
from app.api.supervisor_requests import router as supervisor_requests_router
from app.core.config import settings
from app.database.session import get_db, init_db
from app.database.session import SessionLocal
from app.models.research import Project, ResearchRecord
from app.services.duplication_engine import load_local_dataset_records


logger = logging.getLogger("academia_iq")

# Show Student Invoice and SMTP log lines in the backend console.
if not logger.handlers:
    _console_handler = logging.StreamHandler()
    _console_handler.setFormatter(
        logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    )
    logger.addHandler(_console_handler)
    logger.setLevel(logging.INFO)


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize database tables and reject unsafe production defaults."""
    if settings.APP_ENV.strip().lower() == "production" and settings.has_insecure_default_secret:
        raise RuntimeError("APP_SECRET_KEY must be explicitly configured when APP_ENV=production.")
    init_db()
    if settings.BOOTSTRAP_ADMIN_EMAIL.strip():
        db = SessionLocal()
        try:
            from app.models.research import User
            bootstrap_user = db.query(User).filter(
                User.email == settings.BOOTSTRAP_ADMIN_EMAIL.strip().lower()
            ).first()
            if bootstrap_user is not None:
                bootstrap_user.role = "administrator"
                db.commit()
        finally:
            db.close()
    yield


app = FastAPI(
    title="AcademiaIQ API",
    description="AI-powered academic intelligence, novelty, duplication, and research report platform",
    version="1.0.0",
    lifespan=lifespan,
)

@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
    """Return structured JSON errors without leaking internal stack traces."""
    logger.exception("Unhandled error in AcademiaIQ API: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected internal server error occurred."},
    )


@app.get("/", response_model=None)
def home(request: Request):
    """Serve an informative status page to browsers or JSON metadata to API clients."""
    accept = request.headers.get("accept", "")
    if "text/html" in accept:
        frontend_url = settings.allowed_origins_list[0] if settings.allowed_origins_list else "http://localhost:5173"
        html = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>AcademiaIQ API</title>
    <style>
      body {{ font-family: Inter, system-ui, -apple-system, sans-serif; background: #F7F9FC; color: #243247; margin: 0; padding: 2rem; }}
      .card {{ max-width: 720px; margin: 2rem auto; background: #FFFFFF; border: 1px solid #E4EAF1; border-radius: 16px; padding: 2rem; box-shadow: 0 4px 24px rgba(25,52,82,0.06); }}
      h1 {{ margin: 0 0 0.5rem; color: #193452; }}
      p {{ color: #738196; line-height: 1.6; }}
      .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 0.75rem; margin-top: 1.5rem; }}
      a {{ display: block; text-decoration: none; background: #F7F9FC; border: 1px solid #E4EAF1; color: #193452; padding: 0.85rem 1rem; border-radius: 10px; font-weight: 600; }}
      a:hover {{ border-color: #376DB2; color: #376DB2; }}
      .meta {{ margin-top: 1.5rem; font-size: 0.875rem; color: #738196; }}
    </style>
  </head>
  <body>
    <div class="card">
      <h1>AcademiaIQ API</h1>
      <p>FastAPI backend is running. Use the links below to inspect interactive API documentation, check live health status, or open the React frontend.</p>
      <div class="grid">
        <a href="/docs">Swagger UI (/docs)</a>
        <a href="/redoc">ReDoc (/redoc)</a>
        <a href="/health">Health Check (/health)</a>
        <a href="{frontend_url}">Open Frontend App</a>
      </div>
      <div class="meta">
        Database backend: <strong>{settings.database_backend}</strong> &middot;
        Supabase Auth: <strong>{"configured" if settings.supabase_configured else "not configured (local JWT active)"}</strong>
      </div>
    </div>
  </body>
</html>"""
        return HTMLResponse(content=html)

    return {
        "message": "Welcome to AcademiaIQ API",
        "docs": "/docs",
        "health": "/health",
        "version": "1.0.0",
    }


@app.get("/health")
def health(db: Session = Depends(get_db)):
    """Report runtime health and safe non-secret integration status."""
    dataset_records = len(load_local_dataset_records())
    project_records = db.query(Project).filter(Project.is_public_repository.is_(True)).count()
    research_records = db.query(ResearchRecord).count()
    corpus_records = dataset_records + project_records + research_records
    return {
        "status": "running",
        "project": "AcademiaIQ",
        "database_backend": settings.database_backend,
        "supabase_configured": settings.supabase_configured,
        "corpus_records": corpus_records,
    }


app.include_router(auth_router)
app.include_router(projects_router)
app.include_router(dashboard_router)
app.include_router(feedback_router)
app.include_router(analysis_router)
app.include_router(papers_router)
app.include_router(reports_router)
app.include_router(platform_router)
app.include_router(invoices_router)
app.include_router(approvals_router)
app.include_router(supervisor_requests_router)
app.include_router(research_requests_router)
