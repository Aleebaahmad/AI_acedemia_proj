"""Replace the instructor / faculty directory with the official list.

Run from the backend folder:
    python -m app.seed_instructors

The list keeps the linked login accounts (Ms. Ayesha Malik as HOD and
supervisor, Zoia Tariq as co-supervisor). All other faculty rows have no
email address until an administrator adds one.

instructor_type values:
- "supervisor": can be picked as Supervisor or Co-supervisor
- "co_supervisor": can only be picked as Co-supervisor
"""

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database.session import SessionLocal, init_db  # noqa: E402
from app.models.invoices import Instructor  # noqa: E402
from app.models.research import User  # noqa: E402


BOTH = "supervisor"
CO = "co_supervisor"

FACULTY = [
    {
        "name": "Ms. Ayesha Malik",
        "designation": "HOD",
        "role": "hod",
        "instructor_type": BOTH,
        "area_of_interest": None,
        "email": "zoyarabailce@gmail.com",
        "aliases": ["Ayesha Malik"],
    },
    {
        "name": "Dr. Ali",
        "designation": "Professor",
        "role": "teacher",
        "instructor_type": BOTH,
        "area_of_interest": (
            "Computer vision, Image processing, Embedded systems, AI and ML, NLP, "
            "IoTs, Machine condition monitoring"
        ),
        "email": None,
    },
    {
        "name": "Dr. Shahbaz",
        "designation": "Professor",
        "role": "teacher",
        "instructor_type": BOTH,
        "area_of_interest": None,
        "email": None,
    },
    {
        "name": "Dr. Kashif",
        "designation": "Professor/Chairman",
        "role": "teacher",
        "instructor_type": BOTH,
        "area_of_interest": (
            "ML/DL for Language, Speech, Vision and Cybersecurity, "
            "Building Intelligent Embedded Systems"
        ),
        "email": None,
    },
    {
        "name": "Dr. Yasir",
        "designation": "Associate Professor",
        "role": "teacher",
        "instructor_type": BOTH,
        "area_of_interest": "Computing/Electronics, Commercial, HW and SW",
        "email": None,
    },
    {
        "name": "Dr. Faisal",
        "designation": "Associate Professor",
        "role": "teacher",
        "instructor_type": BOTH,
        "area_of_interest": (
            "AI based Management softwares, Embedded systems with production ready software"
        ),
        "email": None,
    },
    {
        "name": "Dr. Beenish",
        "designation": "Assistant Professor",
        "role": "teacher",
        "instructor_type": BOTH,
        "area_of_interest": (
            "Applied machine learning and agentic AI for ambient assisted living, "
            "smart research and health informatics, indoor localisation for smart universities"
        ),
        "email": None,
    },
    {
        "name": "Dr. Asim",
        "designation": "Assistant Professor",
        "role": "teacher",
        "instructor_type": BOTH,
        "area_of_interest": None,
        "email": None,
    },
    {
        "name": "Dr. Fareed",
        "designation": "Assistant Professor",
        "role": "teacher",
        "instructor_type": BOTH,
        "area_of_interest": "Image Processing / Computer Vision",
        "email": None,
    },
    {
        "name": "Dr. Hina",
        "designation": "Assistant Professor",
        "role": "teacher",
        "instructor_type": BOTH,
        "area_of_interest": "NLP, edTech, IoT",
        "email": None,
    },
    {
        "name": "Dr. Sahar",
        "designation": "Assistant Professor",
        "role": "teacher",
        "instructor_type": BOTH,
        "area_of_interest": (
            "IP/Healthcare/Sensors/ML/Biomedical Signals/Personalized Models"
        ),
        "email": None,
    },
    {
        "name": "Dr. Manzar",
        "designation": "Assistant Professor",
        "role": "teacher",
        "instructor_type": BOTH,
        "area_of_interest": "fintech, deep learning",
        "email": None,
    },
    {
        "name": "Mr. Mohsin",
        "designation": "Lecturer",
        "role": "teacher",
        "instructor_type": BOTH,
        "area_of_interest": "Cyber security, deep learning, machine learning and AI",
        "email": None,
    },
    {
        "name": "Mr. Afeef",
        "designation": "Lecturer",
        "role": "teacher",
        "instructor_type": BOTH,
        "area_of_interest": (
            "Machine Learning/Deep learning, AI, Cyber Security, System Verilog, NLP"
        ),
        "email": None,
    },
    {
        "name": "Ms. Arooj",
        "designation": "Lecturer",
        "role": "teacher",
        "instructor_type": BOTH,
        "area_of_interest": (
            "Artificial Intelligence (Machine learning + Deep learning), "
            "Software Engineering"
        ),
        "email": None,
    },
    {
        "name": "Ms. Sana",
        "designation": "Teaching Fellow",
        "role": "teacher",
        "instructor_type": CO,
        "area_of_interest": "AI, machine learning/Deep Learning",
        "email": None,
    },
    {
        "name": "Ms. Maleeha",
        "designation": "Teaching Fellow",
        "role": "teacher",
        "instructor_type": CO,
        "area_of_interest": "AI (ML & DL), NLP (Large Language Models) & Computer Vision",
        "email": None,
    },
    {
        "name": "Mr. Mudassir",
        "designation": "Teaching Fellow",
        "role": "teacher",
        "instructor_type": CO,
        "area_of_interest": "Fintech, Edtech, Cybersecurity, Computing/Electronics",
        "email": None,
    },
    {
        "name": "Mr. Mujtaba Kamal Pasha",
        "designation": "Teaching Fellow",
        "role": "teacher",
        "instructor_type": CO,
        "area_of_interest": "AI/ML/DL/Website/APP Development",
        "email": None,
    },
    {
        "name": "Mr. Rashad Mahmood",
        "designation": "Teaching Fellow",
        "role": "teacher",
        "instructor_type": CO,
        "area_of_interest": "Network Security, Deep Learning (NLP)",
        "email": None,
    },
    {
        "name": "Ms. Samia",
        "designation": "Teaching Fellow",
        "role": "teacher",
        "instructor_type": CO,
        "area_of_interest": "Machine learning/Deep Learning, NLP & Computer Vision",
        "email": None,
    },
    {
        "name": "Ms. Kainat",
        "designation": "Teaching Fellow",
        "role": "teacher",
        "instructor_type": CO,
        "area_of_interest": None,
        "email": None,
    },
    {
        "name": "Zoia Tariq",
        "designation": None,
        "role": "teacher",
        "instructor_type": CO,
        "area_of_interest": None,
        "email": "zoiastrol@gmail.com",
        "aliases": [],
        "link_user_email": "zoiastrol@gmail.com",
    },
]


def _norm(value: str | None) -> str:
    return (value or "").strip().lower()


def seed_instructors() -> None:
    """Upsert the faculty list, link logins, and remove old sample rows."""
    init_db()
    db = SessionLocal()
    try:
        existing_rows = db.query(Instructor).all()
        kept_ids = set()
        for item in FACULTY:
            email = _norm(item["email"]) or None
            names = {_norm(item["name"])}
            names.update(_norm(alias) for alias in item.get("aliases", []))
            match = None
            if email:
                match = next(
                    (row for row in existing_rows if _norm(row.email) == email), None
                )
            if match is None:
                match = next(
                    (row for row in existing_rows if _norm(row.name) in names), None
                )

            link_email = _norm(item.get("link_user_email") or email)
            user = (
                db.query(User).filter(User.email == link_email).first()
                if link_email
                else None
            )

            if match is None:
                match = Instructor(
                    name=item["name"],
                    email=email,
                    role=item["role"],
                    instructor_type=item["instructor_type"],
                    designation=item["designation"],
                    area_of_interest=item["area_of_interest"],
                    department=None,
                    user_id=user.id if user is not None else None,
                )
                db.add(match)
                db.flush()
                existing_rows.append(match)
                print(f"CREATED {match.name}")
            else:
                match.name = item["name"]
                # Keep an email added outside the seed when the seed has none.
                if email is not None:
                    match.email = email
                match.role = item["role"]
                match.instructor_type = item["instructor_type"]
                match.designation = item["designation"]
                match.area_of_interest = item["area_of_interest"]
                if user is not None and match.user_id is None:
                    match.user_id = user.id
                print(f"UPDATED {match.name}")
            kept_ids.add(match.id)

        for row in existing_rows:
            if row.id not in kept_ids:
                db.delete(row)
                print(f"REMOVED {row.name}")

        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    seed_instructors()
