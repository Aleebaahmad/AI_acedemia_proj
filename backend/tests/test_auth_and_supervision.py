"""End-to-end tests for faculty/student auth, password reset, and supervision lifecycle."""

import hashlib
import os
import secrets
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.models.research import PasswordResetToken, Project, User


@pytest.fixture()
def test_env():
    """Isolated SQLite database + TestClient + session factory."""
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def enable_fk(dbapi_connection, _):
        cur = dbapi_connection.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as client:
        yield client, SessionLocal

    app.dependency_overrides.clear()
    engine.dispose()
    Path(db_path).unlink(missing_ok=True)


def _auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _insert_reset_token(SessionLocal, email: str, expired: bool = False) -> str:
    """Create a known raw token in DB using the exact SHA-256 hashing scheme."""
    raw = secrets.token_urlsafe(32)
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email).first()
        assert user is not None
        ttl = -timedelta(minutes=5) if expired else timedelta(minutes=30)
        db.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=digest,
                used=False,
                expires_at=datetime.now(timezone.utc) + ttl,
            )
        )
        db.commit()
    finally:
        db.close()
    return raw


def test_faculty_signup_login_and_role_restriction(test_env):
    client, _ = test_env

    # Cannot self-register as administrator, hod, or coordinator via faculty-register
    for bad_role in ("administrator", "hod", "coordinator", "admin"):
        r = client.post(
            "/api/v1/auth/faculty-register",
            json={
                "full_name": "Evil User",
                "email": f"{bad_role}@edu.org",
                "password": "StrongPassword123",
                "role": bad_role,
            },
        )
        assert r.status_code == 422, f"Should block self-assigning {bad_role}"

    # Valid supervisor registration creates account immediately & allows login
    reg = client.post(
        "/api/v1/auth/faculty-register",
        json={
            "full_name": "Dr. Ayesha Noor",
            "email": "AYESHA.NOOR@university.edu",
            "password": "FacultyPassword123",
            "institution": "Test University",
            "department": "Computer Science",
            "designation": "Assistant Professor",
            "area_of_interest": "NLP, Federated Learning",
            "role": "supervisor",
        },
    )
    assert reg.status_code == 201, reg.text
    assert reg.json()["user"]["role"] == "supervisor"
    assert reg.json()["user"]["email"] == "ayesha.noor@university.edu"

    # Duplicate email rejected
    dup = client.post(
        "/api/v1/auth/faculty-register",
        json={
            "full_name": "Dr. Duplicate",
            "email": "ayesha.noor@university.edu",
            "password": "AnotherPassword123",
            "role": "supervisor",
        },
    )
    assert dup.status_code == 409

    # Login with exact credentials succeeds (case-insensitive email)
    login_ok = client.post(
        "/api/v1/auth/login",
        json={"email": "ayesha.noor@university.edu", "password": "FacultyPassword123"},
    )
    assert login_ok.status_code == 200, login_ok.text
    fac_headers = _auth_header(login_ok.json()["access_token"])

    # Wrong password fails
    login_bad = client.post(
        "/api/v1/auth/login",
        json={"email": "ayesha.noor@university.edu", "password": "WrongPassword!"},
    )
    assert login_bad.status_code == 401

    # Can access faculty dashboard, cannot access admin endpoints
    assert client.get("/api/v1/faculty/dashboard", headers=fac_headers).status_code == 200
    assert client.get("/api/v1/auth/users", headers=fac_headers).status_code == 403
    assert client.post("/api/v1/analysis/batch", headers=fac_headers).status_code == 403


def test_pending_elevated_faculty_request_gives_clear_403_only_with_correct_password(test_env):
    client, _ = test_env
    req = client.post(
        "/api/v1/auth/faculty-request",
        json={
            "full_name": "Dr. Pending HOD",
            "email": "pendinghod@edu.org",
            "password": "CorrectPassword123",
            "requested_role": "hod",
            "department": "CS",
        },
    )
    assert req.status_code == 201

    # Wrong password -> 401 (does not leak pending account)
    wrong = client.post("/api/v1/auth/login", json={"email": "pendinghod@edu.org", "password": "WrongPassword"})
    assert wrong.status_code == 401

    # Exact matching password -> helpful 403 pending approval message
    right = client.post("/api/v1/auth/login", json={"email": "pendinghod@edu.org", "password": "CorrectPassword123"})
    assert right.status_code == 403
    assert "pending administrator approval" in right.json()["detail"].lower()


def test_password_reset_flow_security_for_student_and_faculty(test_env):
    client, sf = test_env

    # Register student and faculty
    stu = client.post(
        "/api/v1/auth/register",
        json={"email": "stu_reset@edu.org", "password": "OldStudentPassword", "full_name": "Reset Student"},
    )
    assert stu.status_code == 201
    fac = client.post(
        "/api/v1/auth/faculty-register",
        json={"email": "fac_reset@edu.org", "password": "OldFacultyPassword", "full_name": "Reset Faculty", "role": "supervisor"},
    )
    assert fac.status_code == 201

    # Generic response prevents email enumeration
    miss = client.post("/api/v1/auth/forgot-password", json={"email": "nonexistent@edu.org"})
    hit = client.post("/api/v1/auth/forgot-password", json={"email": "fac_reset@edu.org"})
    assert miss.status_code == 200
    assert hit.status_code == 200
    assert miss.json()["message"] == hit.json()["message"]

    # Invalid token fails validation
    bad_val = client.get("/api/v1/auth/reset-password/validate?token=" + "a" * 32)
    assert bad_val.status_code == 200
    assert bad_val.json()["valid"] is False

    # Expired token fails
    expired_raw = _insert_reset_token(sf, "stu_reset@edu.org", expired=True)
    exp_val = client.get(f"/api/v1/auth/reset-password/validate?token={expired_raw}")
    assert exp_val.json()["valid"] is False
    exp_use = client.post(
        "/api/v1/auth/reset-password",
        json={"token": expired_raw, "new_password": "NewStudentPassword"},
    )
    assert exp_use.status_code == 400

    # Valid faculty reset flow: validate -> reset -> old fails -> new works -> reuse fails
    raw_tok = _insert_reset_token(sf, "fac_reset@edu.org", expired=False)
    ok_val = client.get(f"/api/v1/auth/reset-password/validate?token={raw_tok}")
    assert ok_val.json()["valid"] is True

    reset = client.post(
        "/api/v1/auth/reset-password",
        json={"token": raw_tok, "new_password": "NewFacultyPassword99"},
    )
    assert reset.status_code == 200, reset.text

    # Reusing single-use token is rejected
    reuse = client.post(
        "/api/v1/auth/reset-password",
        json={"token": raw_tok, "new_password": "AnotherPassword99"},
    )
    assert reuse.status_code == 400

    # Old password no longer works; new password works
    assert client.post("/api/v1/auth/login", json={"email": "fac_reset@edu.org", "password": "OldFacultyPassword"}).status_code == 401
    assert client.post("/api/v1/auth/login", json={"email": "fac_reset@edu.org", "password": "NewFacultyPassword99"}).status_code == 200


def test_complete_student_faculty_supervision_workflow(test_env):
    client, sf = test_env

    # 1. Two faculty members register + one student registers
    f1 = client.post(
        "/api/v1/auth/faculty-register",
        json={
            "full_name": "Dr. Primary Supervisor",
            "email": "primary@edu.org",
            "password": "FacultyPassword123",
            "department": "CS",
            "designation": "Associate Professor",
            "area_of_interest": "AI, Healthcare",
            "role": "supervisor",
        },
    ).json()
    f2 = client.post(
        "/api/v1/auth/faculty-register",
        json={
            "full_name": "Dr. Other Faculty",
            "email": "other@edu.org",
            "password": "FacultyPassword123",
            "department": "CS",
            "role": "supervisor",
        },
    ).json()
    f3 = client.post(
        "/api/v1/auth/faculty-register",
        json={
            "full_name": "Dr. Main Co-supervisor",
            "email": "cosup@edu.org",
            "password": "FacultyPassword123",
            "department": "CS",
            "role": "co_supervisor",
        },
    ).json()
    stu = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Ali Student", "email": "ali_stu@edu.org", "password": "StudentPassword123"},
    ).json()

    f1_h = _auth_header(f1["access_token"])
    f2_h = _auth_header(f2["access_token"])
    f3_h = _auth_header(f3["access_token"])
    stu_h = _auth_header(stu["access_token"])

    # 2. Student creates FYP project
    proj = client.post(
        "/api/v1/projects",
        headers=stu_h,
        json={
            "title": "AI Crop Disease Detection Mobile System",
            "domain": "AgriTech AI",
            "abstract": "We propose a lightweight vision model for detecting leaf diseases on low-end smartphones offline.",
            "problem_statement": "Farmers lack rapid field diagnostics without stable internet connectivity.",
            "methodology": "Train MobileNetV3 with quantization and benchmark F1-score, latency, and accuracy.",
        },
    )
    assert proj.status_code == 201, proj.text
    proj_id = proj.json()["id"]

    # 3. Student links uploaded document to project
    doc_bytes = b"Abstract\nCrop disease detection using quantized neural networks.\n\nMethodology\nWe evaluate F1 and latency."
    up = client.post(
        "/api/v1/papers/upload",
        headers=stu_h,
        data={"project_id": str(proj_id)},
        files={"file": ("crop_draft.txt", doc_bytes, "text/plain")},
    )
    assert up.status_code == 201, up.text

    # 4. Student discovers faculty in options
    opts = client.get("/api/v1/fyp-supervisor-requests/options", headers=stu_h)
    assert opts.status_code == 200
    f1_entry = next(i for i in opts.json()["instructors"] if i["name"] == "Dr. Primary Supervisor")
    f3_entry = next(i for i in opts.json()["co_supervisors"] if i["name"] == "Dr. Main Co-supervisor")

    # 5. Student submits FYP supervision request linked to project_id
    req = client.post(
        "/api/v1/fyp-supervisor-requests",
        headers=stu_h,
        json={
            "route": "instructor_only",
            "project_id": proj_id,
            "instructor_id": f1_entry["id"],
            "co_supervisor_id": f3_entry["id"],
        },
    )
    assert req.status_code == 201, req.text
    req_id = req.json()["id"]
    assert req.json()["project_title"] == "AI Crop Disease Detection Mobile System"

    # Duplicate pending request blocked with 409
    dup_req = client.post(
        "/api/v1/fyp-supervisor-requests",
        headers=stu_h,
        json={
            "route": "instructor_only",
            "project_id": proj_id,
            "instructor_id": f1_entry["id"],
            "co_supervisor_id": f3_entry["id"],
        },
    )
    assert dup_req.status_code == 409

    # 6. Student cannot access faculty supervision requests endpoint
    assert client.get("/api/v1/faculty/supervision-requests", headers=stu_h).status_code == 403

    # 7. Other faculty cannot see or decide Dr. Primary's request
    assert len(client.get("/api/v1/faculty/supervision-requests", headers=f2_h).json()) == 0
    assert (
        client.post(
            f"/api/v1/faculty/supervision-requests/{req_id}/decision",
            headers=f2_h,
            json={"decision": "approve"},
        ).status_code
        == 403
    )

    # 8. Supervisor and co-supervisor both approve -> project is linked automatically!
    accept = client.post(
        f"/api/v1/faculty/supervision-requests/{req_id}/decision",
        headers=f1_h,
        json={"decision": "approve"},
    )
    assert accept.status_code == 200, accept.text
    assert accept.json()["status"] == "Pending at Instructor"
    accept_co = client.post(
        f"/api/v1/faculty/supervision-requests/{req_id}/decision",
        headers=f3_h,
        json={"decision": "approve"},
    )
    assert accept_co.status_code == 200, accept_co.text
    assert accept_co.json()["status"] == "Approved"

    db = sf()
    try:
        linked = db.get(Project, proj_id)
        assert linked.supervisor_id == f1["user"]["id"]
    finally:
        db.close()

    # 9. Faculty dashboard & Assigned Students reflect the real assignment
    dash = client.get("/api/v1/faculty/dashboard", headers=f1_h).json()
    assert dash["assigned_students"] == 1
    assert dash["accepted_supervision_requests"] == 1
    assert dash["pending_supervision_requests"] == 0

    students = client.get("/api/v1/faculty/students", headers=f1_h).json()
    assert len(students) == 1
    assert students[0]["full_name"] == "Ali Student"

    # Other faculty still sees ZERO students!
    assert len(client.get("/api/v1/faculty/students", headers=f2_h).json()) == 0

    # 10. Student posts progress update -> faculty notified & progress updates
    upd = client.post(
        f"/api/v1/projects/{proj_id}/updates",
        headers=stu_h,
        json={
            "update_type": "update",
            "title": "Dataset collected & baseline trained",
            "content": "Collected 3,000 leaf images and trained initial MobileNetV3 model.",
            "progress_percent": 55,
        },
    )
    assert upd.status_code == 201, upd.text
    note_id = upd.json()["id"]
    assert upd.json()["progress_percent"] == 55

    # Faculty sees student's document & marks update reviewed
    docs = client.get(f"/api/v1/faculty/supervision/{proj_id}/documents", headers=f1_h)
    assert docs.status_code == 200
    assert docs.json()[0]["filename"] == "crop_draft.txt"
    assert client.get(f"/api/v1/faculty/supervision/{proj_id}/documents", headers=f2_h).status_code == 404

    mark = client.patch(
        f"/api/v1/faculty/supervision/{proj_id}/notes/{note_id}",
        headers=f1_h,
        json={"status": "reviewed"},
    )
    assert mark.status_code == 200
    assert mark.json()["status"] == "reviewed"

    # Faculty updates overall project progress
    prog = client.patch(
        f"/api/v1/faculty/proposals/{proj_id}/progress",
        headers=f1_h,
        json={"progress_percent": 70, "status": "development", "note": "Good milestone progress."},
    )
    assert prog.status_code == 200
    assert prog.json()["progress_percent"] == 70

    # Student sees supervisor name and notifications
    proj_detail = client.get(f"/api/v1/projects/{proj_id}", headers=stu_h).json()
    assert proj_detail["supervisor_name"] == "Dr. Primary Supervisor"
    assert proj_detail["progress_percent"] == 70
    stu_notifs = client.get("/api/v1/notifications", headers=stu_h).json()
    assert stu_notifs["unread_count"] >= 3
