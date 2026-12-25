"""Create sample instructor directory records for the Student Invoice module.

Run from the backend folder:
    python -m app.seed_instructors
"""

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database.session import SessionLocal, init_db  # noqa: E402
from app.models.invoices import Instructor  # noqa: E402


SAMPLE_INSTRUCTORS = [
    {
        "name": "Ayesha Malik",
        "email": "ayesha.malik@university.edu",
        "role": "hod",
        "instructor_type": None,
        "department": "Computer Science",
    },
    {
        "name": "Usman Tariq",
        "email": "usman.tariq@university.edu",
        "role": "hod",
        "instructor_type": None,
        "department": "Software Engineering",
    },
    {
        "name": "Ahmed Khan",
        "email": "ahmed.khan@university.edu",
        "role": "teacher",
        "instructor_type": "supervisor",
        "department": "Computer Science",
    },
    {
        "name": "Sara Ali",
        "email": "sara.ali@university.edu",
        "role": "teacher",
        "instructor_type": "supervisor",
        "department": "Computer Science",
    },
    {
        "name": "Bilal Ahmed",
        "email": "bilal.ahmed@university.edu",
        "role": "teacher",
        "instructor_type": "supervisor",
        "department": "Software Engineering",
    },
    {
        "name": "Zoia Tariq",
        "email": "zoiastrol@gmail.com",
        "role": "teacher",
        "instructor_type": "coordinator",
        "department": None,
    },
]


def seed_instructors() -> None:
    """Insert the sample instructors. Skip any email that already exists."""
    init_db()
    db = SessionLocal()
    try:
        for item in SAMPLE_INSTRUCTORS:
            email = item["email"].strip().lower()
            existing = db.query(Instructor).filter(Instructor.email == email).first()
            if existing is not None:
                print(f"SKIP    {existing.name} <{email}> (role={existing.role})")
                continue
            instructor = Instructor(
                name=item["name"],
                email=email,
                role=item["role"],
                instructor_type=item["instructor_type"],
                department=item["department"],
            )
            db.add(instructor)
            db.commit()
            print(f"CREATED {instructor.name} <{email}> (role={instructor.role})")
    finally:
        db.close()


if __name__ == "__main__":
    seed_instructors()
