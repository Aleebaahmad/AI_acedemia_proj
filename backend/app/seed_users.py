"""Create local test accounts when they do not exist yet.

Run from the backend folder:
    python -m app.seed_users
"""

from pathlib import Path
import sys
import uuid

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.security import hash_password  # noqa: E402
from app.database.session import SessionLocal, init_db  # noqa: E402
from app.models.research import User  # noqa: E402


TEST_USERS = [
    {
        "email": "student@test.com",
        "password": "Student123",
        "full_name": "Test Student",
        "role": "student",
    },
    {
        "email": "admin@test.com",
        "password": "Admin123",
        "full_name": "Test Administrator",
        "role": "administrator",
    },
]


def seed_users() -> None:
    """Insert the test accounts. Skip any email that already exists."""
    init_db()
    db = SessionLocal()
    try:
        for item in TEST_USERS:
            email = item["email"].strip().lower()
            existing = db.query(User).filter(User.email == email).first()
            if existing is not None:
                print(f"SKIP    {email} (already exists, role={existing.role})")
                continue
            user = User(
                id=str(uuid.uuid4()),
                email=email,
                full_name=item["full_name"],
                role=item["role"],
                password_hash=hash_password(item["password"]),
                auth_provider="local",
            )
            db.add(user)
            db.commit()
            print(f"CREATED {email} (role={user.role})")
    finally:
        db.close()


if __name__ == "__main__":
    seed_users()
