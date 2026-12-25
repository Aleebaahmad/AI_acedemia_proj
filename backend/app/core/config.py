"""Application settings loaded from environment variables and optional .env file."""

from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BASE_DIR.parent
DATASET_DIR = PROJECT_ROOT / "dataset"


class Settings(BaseSettings):
    """Typed runtime configuration for AcademiaIQ backend."""

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "AcademiaIQ API"
    APP_ENV: str = "development"
    APP_SECRET_KEY: str = "academia-iq-local-dev-secret-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    DATABASE_URL: str = ""

    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_JWT_SECRET: str = ""

    ALLOWED_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173"

    DUPLICATE_NOVELTY_THRESHOLD: float = 0.15
    OVERLAP_NOVELTY_THRESHOLD: float = 0.35
    SEMANTIC_MODEL: str = "sentence-transformers/all-mpnet-base-v2"
    NEGATIVE_TREND_MIN_COUNT: int = 3
    NEGATIVE_TREND_RATIO: float = 0.60
    REDIS_URL: str = ""
    BOOTSTRAP_ADMIN_EMAIL: str = ""
    SEMANTIC_SCHOLAR_API_KEY: str = ""
    DBLP_API_URL: str = "https://dblp.org/search/publ/api"
    SEMANTIC_SCHOLAR_API_URL: str = "https://api.semanticscholar.org/graph/v1"

    @property
    def effective_database_url(self) -> str:
        """Return configured Postgres/Supabase URL or fall back to local SQLite."""
        url = self.DATABASE_URL.strip()
        if url:
            if url.startswith("postgres://"):
                return url.replace("postgres://", "postgresql+psycopg://", 1)
            if url.startswith("postgresql://") and "+psycopg" not in url:
                return url.replace("postgresql://", "postgresql+psycopg://", 1)
            return url
        sqlite_path = (BASE_DIR / "academia_iq.db").as_posix()
        return f"sqlite:///{sqlite_path}"

    @property
    def database_backend(self) -> str:
        """Identify active database engine without exposing credentials."""
        return "postgresql" if self.effective_database_url.startswith("postgresql") else "sqlite"

    @property
    def supabase_configured(self) -> bool:
        """Return True when Supabase project URL and anon key are configured."""
        return bool(self.SUPABASE_URL.strip() and self.SUPABASE_ANON_KEY.strip())

    @property
    def has_insecure_default_secret(self) -> bool:
        """Identify bundled or example secrets before production startup."""
        insecure_values = {
            "academia-iq-local-dev-secret-change-in-production",
            "change-this-to-a-secure-random-string-before-production",
            "change-me",
            "secret",
        }
        return self.APP_SECRET_KEY.strip() in insecure_values or len(self.APP_SECRET_KEY.strip()) < 32

    @property
    def allowed_origins_list(self) -> List[str]:
        """Parse comma-separated CORS origins cleanly."""
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",") if origin.strip()]


settings = Settings()
