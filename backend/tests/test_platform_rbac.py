"""Comprehensive security, RBAC, DOCX upload, faculty review, and privacy-threshold tests."""

import io
import os
import tempfile
import uuid
from pathlib import Path

import pytest
from docx import Document
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.core.security import hash_password
from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.models.invoices import Instructor
from app.models.research import Project, User


@pytest.fixture()
def env_client():
    """Isolated SQLite database + TestClient + direct session factory."""
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    test_engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})

    @event.listens_for(test_engine, "connect")
    def enable_foreign_keys(dbapi_connection, _):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client, TestingSessionLocal

    app.dependency_overrides.clear()
    test_engine.dispose()
    Path(db_path).unlink(missing_ok=True)


def _make_user(session_factory, email: str, full_name: str, role: str, password: str = "StrongPass123"):
    db = session_factory()
    try:
        user = User(
            id=str(uuid.uuid4()),
            email=email,
            full_name=full_name,
            role=role,
            department="Computer Science",
            password_hash=hash_password(password),
            auth_provider="local",
            is_verified=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user.id
    finally:
        db.close()


def _login_headers(client: TestClient, email: str, password: str = "StrongPass123") -> dict:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _make_minimal_docx(text: str) -> bytes:
    """Create a valid minimal .docx document containing the given text."""
    buf = io.BytesIO()
    document = Document()
    document.add_paragraph(text)
    document.save(buf)
    return buf.getvalue()


def test_student_cannot_elevate_role_or_access_faculty_routes(env_client):
    client, _ = env_client
    # Attempt to register as administrator via public endpoint -> forced to student!
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "sneaky@edu.org",
            "password": "StrongPassword123",
            "full_name": "Sneaky Student",
            "role": "administrator",
        },
    )
    assert reg.status_code == 201, reg.text
    assert reg.json()["user"]["role"] == "student"
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # Verify faculty/admin routes return 403
    assert client.get("/api/v1/faculty/dashboard", headers=headers).status_code == 403
    assert client.get("/api/v1/faculty/proposals", headers=headers).status_code == 403
    assert client.get("/api/v1/faculty/students", headers=headers).status_code == 403
    assert client.get("/api/v1/faculty/analytics", headers=headers).status_code == 403
    assert client.get("/api/v1/auth/users", headers=headers).status_code == 403
    assert client.get("/api/v1/auth/faculty-requests", headers=headers).status_code == 403
    assert client.get("/api/v1/feedback/coordinator/analytics", headers=headers).status_code == 403
    assert client.post("/api/v1/analysis/batch", headers=headers).status_code == 403


def test_faculty_access_request_requires_admin_approval(env_client):
    client, sf = env_client
    _make_user(sf, "admin@edu.org", "Admin User", "administrator")
    admin_headers = _login_headers(client, "admin@edu.org")

    # Submit public faculty access request
    req = client.post(
        "/api/v1/auth/faculty-request",
        json={
            "full_name": "Dr. Sana Tariq",
            "email": "sana@edu.org",
            "password": "FacultyPassword123",
            "department": "Computer Science",
            "designation": "Assistant Professor",
            "requested_role": "supervisor",
            "justification": "FYP Supervisor Batch 2026",
        },
    )
    assert req.status_code == 201, req.text
    req_id = req.json()["id"]
    assert req.json()["status"] == "pending"

    # Cannot log in before admin approval (returns 403 only with matching password, 401 otherwise)
    login_wrong = client.post("/api/v1/auth/login", json={"email": "sana@edu.org", "password": "WrongPassword123"})
    assert login_wrong.status_code == 401
    login_before = client.post("/api/v1/auth/login", json={"email": "sana@edu.org", "password": "FacultyPassword123"})
    assert login_before.status_code == 403
    assert "pending administrator approval" in login_before.json()["detail"].lower()

    # Admin approves request
    approved = client.post(
        f"/api/v1/auth/faculty-requests/{req_id}/approve",
        headers=admin_headers,
        json={"assigned_role": "supervisor", "note": "Verified faculty ID"},
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["status"] == "approved"

    # Now faculty can log in and access faculty portal!
    fac_headers = _login_headers(client, "sana@edu.org", "FacultyPassword123")
    dash = client.get("/api/v1/faculty/dashboard", headers=fac_headers)
    assert dash.status_code == 200
    assert dash.json()["scope"] == "assigned"


def test_supervisor_isolation_and_human_in_the_loop_review(env_client):
    client, sf = env_client
    sup_a_id = _make_user(sf, "sup_a@edu.org", "Supervisor A", "supervisor")
    _make_user(sf, "sup_b@edu.org", "Supervisor B", "supervisor")
    _make_user(sf, "coord@edu.org", "Coordinator", "coordinator")
    _make_user(sf, "stu1@edu.org", "Student One", "student")

    stu_headers = _login_headers(client, "stu1@edu.org")
    sup_a_headers = _login_headers(client, "sup_a@edu.org")
    sup_b_headers = _login_headers(client, "sup_b@edu.org")
    coord_headers = _login_headers(client, "coord@edu.org")

    # Student creates structured FYP proposal
    proj = client.post(
        "/api/v1/projects",
        headers=stu_headers,
        json={
            "title": "Explainable AI for Diabetic Retinopathy Screening",
            "domain": "Healthcare AI",
            "department": "Computer Science",
            "academic_year": "2026",
            "abstract": "We propose an interpretable convolutional neural network for grading diabetic retinopathy severity with saliency maps.",
            "problem_statement": "Black-box medical models lack clinician trust and transparent failure explanations.",
            "objectives": "Train calibrated CNN baseline, produce Grad-CAM explanations, evaluate F1 and AUC.",
            "proposed_solution": "Combine EfficientNet backbone with uncertainty estimation and clinician review dashboard.",
            "methodology": "Evaluate on benchmark fundus image dataset using accuracy, AUC, precision, recall, and ablation baselines.",
            "limitations": "Requires external multi-hospital validation.",
            "keywords": "diabetic retinopathy, explainable ai, grad-cam",
        },
    )
    assert proj.status_code == 201, proj.text
    proj_id = proj.json()["id"]
    assert "common_concepts" in proj.json()["analysis_summary"]["novelty"]
    assert "distinctive_aspects" in proj.json()["analysis_summary"]["novelty"]
    assert "evidence_limitations" in proj.json()["analysis_summary"]["novelty"]

    # Assign Supervisor A in DB
    db = sf()
    try:
        row = db.get(Project, proj_id)
        row.supervisor_id = sup_a_id
        db.commit()
    finally:
        db.close()

    # Supervisor B (unassigned) cannot view or review Student One's proposal
    assert client.get(f"/api/v1/projects/{proj_id}", headers=sup_b_headers).status_code == 404
    unauth_review = client.post(
        f"/api/v1/faculty/proposals/{proj_id}/review",
        headers=sup_b_headers,
        json={"decision": "approved", "reason": "Unauthorized attempt"},
    )
    assert unauth_review.status_code == 403
    assert len(client.get("/api/v1/faculty/proposals", headers=sup_b_headers).json()) == 0

    # Supervisor A (assigned) CAN review and request revisions
    rev = client.post(
        f"/api/v1/faculty/proposals/{proj_id}/review",
        headers=sup_a_headers,
        json={
            "decision": "revision_requested",
            "reason": "Clarify dataset licensing and cross-hospital validation strategy.",
            "comments": "Good technical direction overall.",
        },
    )
    assert rev.status_code == 201, rev.text
    assert rev.json()["decision"] == "revision_requested"
    assert rev.json()["ai_novelty_score"] is not None

    # Supervision workspace note
    note = client.post(
        f"/api/v1/faculty/supervision/{proj_id}/notes",
        headers=sup_a_headers,
        json={
            "note_type": "milestone",
            "title": "Dataset Ethics Review",
            "content": "Upload dataset usage declaration before next meeting.",
            "due_date": "2027-01-15",
        },
    )
    assert note.status_code == 201, note.text

    # Student receives notification and sees review & supervision note
    notifs = client.get("/api/v1/notifications", headers=stu_headers)
    assert notifs.status_code == 200
    assert notifs.json()["unread_count"] >= 2

    # Coordinator can run department batch duplication & view analytics
    batch = client.post("/api/v1/analysis/batch", headers=coord_headers)
    assert batch.status_code == 200
    assert "domain_distribution" in batch.json()
    assert "year_comparison" in batch.json()

    # Decision history logs human decision separately from AI score
    hist = client.get("/api/v1/faculty/decision-history", headers=sup_a_headers)
    assert hist.status_code == 200
    assert hist.json()[0]["decision"] == "revision_requested"


def test_docx_extraction_and_privacy_threshold_student_voice(env_client):
    client, sf = env_client
    _make_user(sf, "stu_doc@edu.org", "Doc Student", "student")
    _make_user(sf, "sup_priv@edu.org", "Supervisor", "supervisor")
    _make_user(sf, "hod@edu.org", "HOD User", "hod")

    stu_headers = _login_headers(client, "stu_doc@edu.org")
    sup_headers = _login_headers(client, "sup_priv@edu.org")
    hod_headers = _login_headers(client, "hod@edu.org")

    # 1. Valid DOCX document upload & extraction
    docx_text = (
        "Abstract We propose a transformer pipeline for automated academic literature screening. "
        "Methodology We evaluate precision recall and F1 metrics against baseline classifiers."
    )
    docx_bytes = _make_minimal_docx(docx_text)
    up = client.post(
        "/api/v1/papers/upload",
        headers=stu_headers,
        files={"file": ("proposal.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert up.status_code == 201, up.text
    data = up.json()
    assert data["file_type"] == "docx"
    assert "Abstract" in data["detected_sections"]
    assert "Methodology" in data["detected_sections"]
    assert data["word_count"] > 10
    assert data["summary_notes"]["ai_writing_assessment"]["available"] is False
    saved_papers = client.get("/api/v1/papers", headers=stu_headers)
    assert saved_papers.status_code == 200
    saved_docx = next(paper for paper in saved_papers.json() if paper["id"] == data["id"])
    assert saved_docx["detected_sections"] == data["detected_sections"]
    assert saved_docx["word_count"] == data["word_count"]

    # 2. Student Voice privacy threshold (<3 hides individual anonymized comments)
    fb1 = client.post(
        "/api/v1/feedback",
        headers=stu_headers,
        json={"category": "supervisor", "language": "roman_urdu", "rating": 4, "comment": "Ustad bht helpful aur clear hain."},
    )
    assert fb1.status_code == 201

    # Supervisor CANNOT access cross-student feedback analytics
    assert client.get("/api/v1/feedback/coordinator/analytics", headers=sup_headers).status_code == 403

    # HOD sees aggregated count, NOT individual comment while below threshold (3)
    hod_view_low = client.get("/api/v1/feedback/coordinator/analytics", headers=hod_headers)
    assert hod_view_low.status_code == 200
    assert hod_view_low.json()["aggregation_threshold_met"] is False
    assert hod_view_low.json()["anonymised_feedback"] == []

    # Add 2 more submissions -> meets threshold (3)
    for txt in ["Lab internet is slow and confusing.", "Course content is clear and useful."]:
        client.post(
            "/api/v1/feedback",
            headers=stu_headers,
            json={"category": "facilities", "language": "english", "rating": 3, "comment": txt},
        )
    hod_view_met = client.get("/api/v1/feedback/coordinator/analytics", headers=hod_headers)
    assert hod_view_met.status_code == 200
    assert hod_view_met.json()["aggregation_threshold_met"] is True
    assert len(hod_view_met.json()["anonymised_feedback"]) == 3
    # Ensure zero user identifiers leaked
    for row in hod_view_met.json()["anonymised_feedback"]:
        assert "user_id" not in row
        assert "email" not in row


def test_invalid_docx_upload_is_rejected(env_client):
    client, sf = env_client
    _make_user(sf, "stu_invalid_doc@edu.org", "Invalid DOCX Student", "student")
    headers = _login_headers(client, "stu_invalid_doc@edu.org")

    response = client.post(
        "/api/v1/papers/upload",
        headers=headers,
        files={
            "file": (
                "broken.docx",
                b"not a valid DOCX archive",
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Unable to parse DOCX file. Please upload a valid Word (.docx) document."
    )


def test_faculty_directory_hides_emails_from_students(env_client):
    client, sf = env_client
    _make_user(sf, "stu_dir@edu.org", "Student", "student")
    _make_user(sf, "adm_dir@edu.org", "Admin", "administrator")
    db = sf()
    try:
        db.add(Instructor(name="Dr. Ali", designation="Professor", role="teacher", instructor_type="supervisor", email="ali@secret.edu"))
        db.commit()
    finally:
        db.close()

    stu_res = client.get("/api/v1/faculty/directory", headers=_login_headers(client, "stu_dir@edu.org"))
    assert stu_res.status_code == 200
    assert stu_res.json()[0]["email"] is None
    assert stu_res.json()[0]["has_email"] is True

    adm_res = client.get("/api/v1/faculty/directory", headers=_login_headers(client, "adm_dir@edu.org"))
    assert adm_res.status_code == 200
    assert adm_res.json()[0]["email"] == "ali@secret.edu"
