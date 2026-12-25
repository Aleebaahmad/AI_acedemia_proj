"""Database engine, session factory, and initialization helpers."""

from typing import Generator
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.database.base import Base


def _build_engine():
    url = settings.effective_database_url
    if url.startswith("sqlite"):
        return create_engine(url, connect_args={"check_same_thread": False})
    return create_engine(url, pool_pre_ping=True)


engine = _build_engine()

if settings.effective_database_url.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _enable_sqlite_foreign_keys(dbapi_connection, _: object) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def _migrate_sqlite_instructors() -> None:
    """Add new instructor columns to an existing local SQLite database."""
    if not settings.effective_database_url.startswith("sqlite"):
        return
    with engine.begin() as conn:
        columns = {row[1] for row in conn.exec_driver_sql("PRAGMA table_info(instructors)")}
        if not columns:
            return
        if "user_id" not in columns:
            conn.exec_driver_sql(
                "ALTER TABLE instructors ADD COLUMN user_id VARCHAR(36) "
                "REFERENCES users(id) ON DELETE SET NULL"
            )
        if "instructor_type" not in columns:
            conn.exec_driver_sql(
                "ALTER TABLE instructors ADD COLUMN instructor_type VARCHAR(20)"
            )
        conn.exec_driver_sql(
            "CREATE UNIQUE INDEX IF NOT EXISTS ix_instructors_user_id "
            "ON instructors (user_id)"
        )


def init_db() -> None:
    """Create database tables if they do not exist."""
    import app.models.research  # noqa: F401
    import app.models.invoices  # noqa: F401
    Base.metadata.create_all(bind=engine)
    _migrate_sqlite_instructors()


def get_db() -> Generator[Session, None, None]:
    """Yield a scoped SQLAlchemy session for FastAPI endpoints."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
