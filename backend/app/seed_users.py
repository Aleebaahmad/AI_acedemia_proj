"""Create local test accounts and link HOD / instructor logins.

Run from the backend folder:
    python -m app.seed_users

Safe to run more than once. Existing users are kept and not changed.
"""

from pathlib import Path
import sys
import uuid

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.security import hash_password  # noqa: E402
from app.database.session import SessionLocal, init_db  # noqa: E402
from app.models.invoices import Instructor  # noqa: E402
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
    {
        "email": "maybeonedayiwish@gmail.com",
        "password": "bela45",
        "full_name": "Bela",
        "role": "student",
    },
    {
        "email": "zoyarabailce@gmail.com",
        "password": "zoya67",
        "full_name": "Ayesha Malik",
        "role": "hod",
    },
    {
        "email": "zoiastrol@gmail.com",
        "password": "ASK89",
        "full_name": "Zoia Tariq",
        "role": "instructor",
    },
]

# Link a login account to an instructor directory row.
INSTRUCTOR_LINKS = [
    {
        "user_email": "zoyarabailce@gmail.com",
        "name": "Ms. Ayesha Malik",
        "email": "zoyarabailce@gmail.com",
        "role": "hod",
        "instructor_type": "supervisor",
        "department": "Computer Science",
    },
    {
        "user_email": "zoiastrol@gmail.com",
        "name": "Zoia Tariq",
        "email": "zoiastrol@gmail.com",
        "role": "teacher",
        "instructor_type": "co_supervisor",
        "department": None,
    },
]


def seed_users() -> None:
    """Insert test accounts and link the instructor profiles."""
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

        for link in INSTRUCTOR_LINKS:
            user = (
                db.query(User)
                .filter(User.email == link["user_email"].strip().lower())
                .first()
            )
            if user is None:
                print(f"MISSING user {link['user_email']} for instructor link")
                continue
            instructor = (
                db.query(Instructor)
                .filter(Instructor.email == link["email"].strip().lower())
                .first()
            )
            if instructor is None:
                instructor = (
                    db.query(Instructor).filter(Instructor.name == link["name"]).first()
                )
            if instructor is None and link["name"] == "Ms. Ayesha Malik":
                instructor = (
                    db.query(Instructor).filter(Instructor.name == "Ayesha Malik").first()
                )
            if instructor is None:
                instructor = Instructor(
                    name=link["name"],
                    email=link["email"].strip().lower(),
                    role=link["role"],
                    department=link["department"],
                )
                db.add(instructor)
                print(f"CREATED instructor {link['name']} <{link['email']}>")
            instructor.name = link["name"]
            instructor.email = link["email"].strip().lower()
            instructor.role = link["role"]
            if link["instructor_type"]:
                instructor.instructor_type = link["instructor_type"]
            instructor.user_id = user.id
            db.commit()
            print(
                f"LINKED  {link['name']} <{instructor.email}> -> user {user.email}"
            )
    finally:
        db.close()


if __name__ == "__main__":
    seed_users()
