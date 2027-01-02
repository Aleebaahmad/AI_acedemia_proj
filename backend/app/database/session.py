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
    """Migrate the instructors table for the faculty directory.

    Rebuilds the table when email is NOT NULL or unique (SQLite cannot drop
    those constraints in place). Older databases are moved to the new schema
    with nullable, non-unique emails, designation and area_of_interest.
    instructor_type 'coordinator' is renamed to 'co_supervisor'.
    """
    if not settings.effective_database_url.startswith("sqlite"):
        return
    raw = engine.raw_connection()
    try:
        raw.isolation_level = None
        cursor = raw.cursor()
        cursor.execute("PRAGMA table_info(instructors)")
        info = cursor.fetchall()
        if not info:
            return
        columns = {row[1] for row in info}
        email_notnull = any(row[1] == "email" and row[3] == 1 for row in info)
        unique_email = False
        cursor.execute("PRAGMA index_list(instructors)")
        for idx in cursor.fetchall():
            if idx[2]:
                cursor.execute(f"PRAGMA index_info('{idx[1]}')")
                if [col[2] for col in cursor.fetchall()] == ["email"]:
                    unique_email = True

        needs_rebuild = (
            email_notnull
            or unique_email
            or "designation" not in columns
            or "area_of_interest" not in columns
        )
        if needs_rebuild:
            wanted = (
                "id",
                "name",
                "email",
                "role",
                "department",
                "user_id",
                "instructor_type",
                "designation",
                "area_of_interest",
                "created_at",
            )
            copy_cols = [col for col in wanted if col in columns]
            col_list = ", ".join(copy_cols)
            cursor.execute("PRAGMA foreign_keys=OFF")
            cursor.execute("BEGIN")
            cursor.execute(
                "CREATE TABLE instructors_new ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT,"
                "name VARCHAR(150) NOT NULL,"
                "email VARCHAR(255),"
                "role VARCHAR(30) NOT NULL DEFAULT 'teacher',"
                "department VARCHAR(150),"
                "user_id VARCHAR(36) REFERENCES users(id) ON DELETE SET NULL,"
                "instructor_type VARCHAR(20),"
                "designation VARCHAR(150),"
                "area_of_interest TEXT,"
                "created_at DATETIME)"
            )
            cursor.execute(
                f"INSERT INTO instructors_new ({col_list}) "
                f"SELECT {col_list} FROM instructors"
            )
            cursor.execute("DROP TABLE instructors")
            cursor.execute("ALTER TABLE instructors_new RENAME TO instructors")
            cursor.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS ix_instructors_user_id "
                "ON instructors (user_id)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS ix_instructors_email "
                "ON instructors (email)"
            )
            cursor.execute("COMMIT")
            cursor.execute("PRAGMA foreign_keys=ON")
            columns = set(copy_cols) | {"designation", "area_of_interest"}

        cursor.execute("BEGIN")
        cursor.execute(
            "UPDATE instructors SET instructor_type = 'co_supervisor' "
            "WHERE instructor_type = 'coordinator'"
        )
        if "designation" not in columns:
            cursor.execute(
                "ALTER TABLE instructors ADD COLUMN designation VARCHAR(150)"
            )
        if "area_of_interest" not in columns:
            cursor.execute(
                "ALTER TABLE instructors ADD COLUMN area_of_interest TEXT"
            )
        cursor.execute("COMMIT")
    finally:
        raw.close()


def _migrate_sqlite_applications() -> None:
    """Add new application columns to an existing local SQLite database."""
    if not settings.effective_database_url.startswith("sqlite"):
        return
    with engine.begin() as conn:
        columns = {row[1] for row in conn.exec_driver_sql("PRAGMA table_info(applications)")}
        if not columns:
            return
        if "route" not in columns:
            conn.exec_driver_sql(
                "ALTER TABLE applications ADD COLUMN route VARCHAR(30) "
                "NOT NULL DEFAULT 'hod_then_instructor'"
            )
        if "file_size" not in columns:
            conn.exec_driver_sql("ALTER TABLE applications ADD COLUMN file_size INTEGER")
        for column in ("approved_by_hod", "approved_by_instructor", "rejected_by"):
            if column not in columns:
                conn.exec_driver_sql(
                    f"ALTER TABLE applications ADD COLUMN {column} INTEGER "
                    "REFERENCES instructors(id) ON DELETE SET NULL"
                )
        if "is_urgent" not in columns:
            conn.exec_driver_sql(
                "ALTER TABLE applications ADD COLUMN is_urgent BOOLEAN NOT NULL DEFAULT 0"
            )
        if "urgency_reason" not in columns:
            conn.exec_driver_sql(
                "ALTER TABLE applications ADD COLUMN urgency_reason TEXT"
            )


def _migrate_sqlite_supervisor_requests() -> None:
    """Add optional co-supervisor and project columns to an existing SQLite database."""
    if not settings.effective_database_url.startswith("sqlite"):
        return
    with engine.begin() as conn:
        columns = {
            row[1]
            for row in conn.exec_driver_sql("PRAGMA table_info(supervisor_requests)")
        }
        if columns and "co_supervisor_id" not in columns:
            conn.exec_driver_sql(
                "ALTER TABLE supervisor_requests ADD COLUMN co_supervisor_id INTEGER "
                "REFERENCES instructors(id) ON DELETE SET NULL"
            )
        additions = [
            (
                "approved_by_co_supervisor",
                "INTEGER REFERENCES instructors(id) ON DELETE SET NULL",
            ),
            ("file_name", "VARCHAR(255)"),
            ("file_path", "VARCHAR(500)"),
            ("file_size", "INTEGER"),
            (
                "project_id",
                "INTEGER REFERENCES projects(id) ON DELETE SET NULL",
            ),
        ]
        if columns:
            for col_name, col_def in additions:
                if col_name not in columns:
                    conn.exec_driver_sql(
                        f"ALTER TABLE supervisor_requests ADD COLUMN {col_name} {col_def}"
                    )


def _migrate_sqlite_users() -> None:
    """Add additive profile and multi-role columns to existing SQLite users table."""
    if not settings.effective_database_url.startswith("sqlite"):
        return
    additions = [
        ("secondary_roles", "TEXT NOT NULL DEFAULT '[]'"),
        ("department", "VARCHAR(150)"),
        ("bio", "TEXT"),
        ("research_interests", "TEXT"),
        ("is_verified", "BOOLEAN NOT NULL DEFAULT 1"),
    ]
    with engine.begin() as conn:
        columns = {row[1] for row in conn.exec_driver_sql("PRAGMA table_info(users)")}
        if not columns:
            return
        for col_name, col_def in additions:
            if col_name not in columns:
                conn.exec_driver_sql(f"ALTER TABLE users ADD COLUMN {col_name} {col_def}")


def _migrate_sqlite_projects() -> None:
    """Add additive FYP lifecycle, repository, and supervision columns to projects."""
    if not settings.effective_database_url.startswith("sqlite"):
        return
    additions = [
        ("department", "VARCHAR(150)"),
        ("academic_year", "VARCHAR(20)"),
        ("objectives", "TEXT"),
        ("proposed_solution", "TEXT"),
        ("limitations", "TEXT"),
        ("review_status", "VARCHAR(40) NOT NULL DEFAULT 'pending'"),
        ("supervisor_id", "VARCHAR(36) REFERENCES users(id) ON DELETE SET NULL"),
        ("co_supervisor_id", "VARCHAR(36) REFERENCES users(id) ON DELETE SET NULL"),
        ("is_public_repository", "BOOLEAN NOT NULL DEFAULT 0"),
        ("deadline", "VARCHAR(40)"),
        ("progress_percent", "INTEGER NOT NULL DEFAULT 0"),
        ("version", "INTEGER NOT NULL DEFAULT 1"),
    ]
    with engine.begin() as conn:
        columns = {row[1] for row in conn.exec_driver_sql("PRAGMA table_info(projects)")}
        if not columns:
            return
        for col_name, col_def in additions:
            if col_name not in columns:
                conn.exec_driver_sql(f"ALTER TABLE projects ADD COLUMN {col_name} {col_def}")


def _migrate_sqlite_feedback() -> None:
    """Add language and anonymity flag columns to feedback table."""
    if not settings.effective_database_url.startswith("sqlite"):
        return
    additions = [
        ("language", "VARCHAR(30) NOT NULL DEFAULT 'english'"),
        ("is_anonymous", "BOOLEAN NOT NULL DEFAULT 1"),
    ]
    with engine.begin() as conn:
        columns = {row[1] for row in conn.exec_driver_sql("PRAGMA table_info(feedback)")}
        if not columns:
            return
        for col_name, col_def in additions:
            if col_name not in columns:
                conn.exec_driver_sql(f"ALTER TABLE feedback ADD COLUMN {col_name} {col_def}")


def init_db() -> None:
    """Create database tables if they do not exist."""
    import app.models.research  # noqa: F401
    import app.models.invoices  # noqa: F401
    Base.metadata.create_all(bind=engine)
    _migrate_sqlite_users()
    _migrate_sqlite_projects()
    _migrate_sqlite_feedback()
    _migrate_sqlite_instructors()
    _migrate_sqlite_applications()
    _migrate_sqlite_supervisor_requests()


def get_db() -> Generator[Session, None, None]:
    """Yield a scoped SQLAlchemy session for FastAPI endpoints."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
