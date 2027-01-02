"""Tests for label-list emails, removed student message, FYP and Research modules."""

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
from app.models.invoices import Application, Instructor, ResearchRequest
from app.models.research import User
from app.services import invoice_service, research_service


@pytest.fixture()
def env(monkeypatch):
    """Isolated SQLite database, TestClient, session factory, and email capture."""
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    test_engine = create_engine(
        f"sqlite:///{db_path}", connect_args={"check_same_thread": False}
    )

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

    sent = []

    def fake_send_email(to_email, subject, body, **kwargs):
        sent.append(
            {
                "to": to_email,
                "subject": subject,
                "body": body,
                "html_body": kwargs.get("html_body"),
                "urgent": kwargs.get("urgent", False),
            }
        )

    monkeypatch.setattr(invoice_service, "send_email", fake_send_email)

    with TestClient(app) as client:
        yield client, TestingSessionLocal, sent

    app.dependency_overrides.clear()
    cleanup_db = TestingSessionLocal()
    try:
        for row in cleanup_db.query(Application).all():
            invoice_service.resolve_file_path(row).unlink(missing_ok=True)
    finally:
        cleanup_db.close()
    test_engine.dispose()
    Path(db_path).unlink(missing_ok=True)


def _make_user(sf, email, full_name, role):
    db = sf()
    try:
        user = User(
            id=str(uuid.uuid4()),
            email=email,
            full_name=full_name,
            role=role,
            department="Computer Science",
            password_hash=hash_password("StrongPass123"),
            auth_provider="local",
            is_verified=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user.id
    finally:
        db.close()


def _login(client, email):
    resp = client.post(
        "/api/v1/auth/login", json={"email": email, "password": "StrongPass123"}
    )
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _make_faculty(sf, user_id=None, **kwargs):
    db = sf()
    try:
        row = Instructor(user_id=user_id, **kwargs)
        db.add(row)
        db.commit()
        db.refresh(row)
        return row.id
    finally:
        db.close()


def _docx(text):
    buf = io.BytesIO()
    doc = Document()
    doc.add_paragraph(text)
    doc.save(buf)
    return buf.getvalue()


def test_research_module_blocks_no_email_and_sends_one_email(env):
    client, sf, sent = env
    _make_user(sf, "stu_r@edu.org", "Sara Student", "student")
    no_email_id = _make_faculty(
        sf, name="Dr. No Mail", role="teacher", instructor_type=None
    )
    with_email_id = _make_faculty(
        sf,
        name="Dr. Zoia Tariq",
        email="zoia@edu.org",
        role="teacher",
        instructor_type="co_supervisor",
        designation="Assistant Professor",
        area_of_interest="Agentic AI",
    )
    headers = _login(client, "stu_r@edu.org")

    options = client.get("/api/v1/research-requests/faculty", headers=headers)
    assert options.status_code == 200
    rows = options.json()
    assert {row["name"] for row in rows} == {"Dr. No Mail", "Dr. Zoia Tariq"}
    for row in rows:
        assert "email" not in row
    assert next(r for r in rows if r["id"] == with_email_id)["has_email"] is True

    blocked = client.post(
        "/api/v1/research-requests",
        headers=headers,
        json={"faculty_id": no_email_id, "topic_note": "Quantum"},
    )
    assert blocked.status_code == 400
    assert blocked.json()["detail"] == (
        "This faculty member has no email address yet. Ask the administrator to add it."
    )
    assert sent == []

    created = client.post(
        "/api/v1/research-requests",
        headers=headers,
        json={"faculty_id": with_email_id, "topic_note": "Quantum"},
    )
    assert created.status_code == 201, created.text
    data = created.json()
    assert data["status"] == "sent"
    assert data["sent_at"] is not None
    assert len(sent) == 1
    email = sent[0]
    assert email["to"] == "zoia@edu.org"
    assert email["subject"] == "Research Request from Sara Student — Quantum"
    assert "Dear Dr. Zoia Tariq," in email["body"]
    assert "I am Sara Student, a student at your department." in email["body"]
    assert "Student\tSara Student (stu_r@edu.org)" in email["body"]
    assert "Research area\tQuantum" in email["body"]
    assert "Regards,\nSara Student" in email["body"]
    assert "Approve" not in email["body"]
    assert "Reject" not in email["body"]

    listed = client.get("/api/v1/research-requests", headers=headers)
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    empty = client.post(
        "/api/v1/research-requests",
        headers=headers,
        json={"faculty_id": with_email_id, "topic_note": "   "},
    )
    assert empty.status_code == 400
    too_long = client.post(
        "/api/v1/research-requests",
        headers=headers,
        json={"faculty_id": with_email_id, "topic_note": "x" * 301},
    )
    assert too_long.status_code == 400


def test_research_module_records_failed_send(env, monkeypatch):
    client, sf, _ = env
    _make_user(sf, "stu_f@edu.org", "Failing Student", "student")
    faculty_id = _make_faculty(
        sf, name="Dr. Mail", email="mail@edu.org", role="teacher", instructor_type=None
    )
    headers = _login(client, "stu_f@edu.org")

    def boom(*args, **kwargs):
        raise RuntimeError("SMTP down")

    monkeypatch.setattr(invoice_service, "send_email", boom)
    resp = client.post(
        "/api/v1/research-requests",
        headers=headers,
        json={"faculty_id": faculty_id, "topic_note": "AI in Medical"},
    )
    assert resp.status_code == 502
    db = sf()
    try:
        rows = db.query(ResearchRequest).all()
        assert len(rows) == 1
        assert rows[0].status == "failed"
        assert rows[0].sent_at is None
    finally:
        db.close()


def test_fyp_module_is_separate_and_email_has_no_student_message(env):
    client, sf, sent = env
    _make_user(sf, "stu_fyp@edu.org", "Fyp Student", "student")
    fyp_id = _make_faculty(
        sf,
        name="Dr. Fyp",
        email="fyp@edu.org",
        role="teacher",
        instructor_type="supervisor",
        area_of_interest="NLP",
    )
    _make_faculty(sf, name="Dr. Research Only", email="res@edu.org", role="teacher")
    headers = _login(client, "stu_fyp@edu.org")

    options = client.get("/api/v1/fyp-supervisor-requests/options", headers=headers)
    assert options.status_code == 200
    names = [row["name"] for row in options.json()["instructors"]]
    assert names == ["Dr. Fyp"]

    # Old combined endpoint is gone.
    assert client.get("/api/v1/supervisor-requests", headers=headers).status_code == 404

    # Research faculty is not accepted by the FYP module.
    db = sf()
    try:
        research_id = db.query(Instructor).filter(Instructor.name == "Dr. Research Only").first().id
    finally:
        db.close()
    bad = client.post(
        "/api/v1/fyp-supervisor-requests",
        headers=headers,
        json={"route": "instructor_only", "instructor_id": research_id},
    )
    assert bad.status_code == 400

    resp = client.post(
        "/api/v1/fyp-supervisor-requests",
        headers=headers,
        json={"route": "instructor_only", "instructor_id": fyp_id},
    )
    assert resp.status_code == 201, resp.text
    assert resp.json()["request_type"] == "fyp_supervisor"
    assert len(sent) == 1
    email = sent[0]
    assert email["to"] == "fyp@edu.org"
    assert "Student\tFyp Student (stu_fyp@edu.org)" in email["body"]
    assert "Request type\tFYP supervisor" in email["body"]
    assert "Route\t" in email["body"]
    assert "Student message" not in email["body"]
    assert "(No message)" not in email["body"]
    assert "Message" not in (email["html_body"] or "")

    # Research module does not return FYP requests.
    listed = client.get("/api/v1/research-requests", headers=headers)
    assert listed.status_code == 200
    assert listed.json() == []


def test_invoice_emails_use_label_list_and_remove_student_message(env):
    client, sf, sent = env
    student_id = _make_user(sf, "stu_inv@edu.org", "Bela Student", "student")
    hod_user_id = _make_user(sf, "hod_inv@edu.org", "Ms. Ayesha Malik", "hod")
    teacher_user_id = _make_user(sf, "teach_inv@edu.org", "Zoia Tariq", "instructor")
    _make_faculty(
        sf,
        user_id=hod_user_id,
        name="Ms. Ayesha Malik",
        email="hod@edu.org",
        role="hod",
        instructor_type="supervisor",
    )
    _make_faculty(
        sf,
        user_id=teacher_user_id,
        name="Zoia Tariq",
        email="teacher@edu.org",
        role="teacher",
        instructor_type="co_supervisor",
    )
    student_headers = _login(client, "stu_inv@edu.org")
    hod_headers = _login(client, "hod_inv@edu.org")
    teacher_headers = _login(client, "teach_inv@edu.org")

    docx_bytes = _docx("Addressed to Ms. Ayesha Malik and Zoia Tariq.")
    submit = client.post(
        "/api/v1/invoices/submit",
        headers=student_headers,
        data={"route": "hod_then_instructor"},
        files={
            "file": (
                "invoice.docx",
                docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert submit.status_code == 201, submit.text
    app_id = submit.json()["id"]
    assert len(sent) == 1
    hod_mail = sent[0]
    assert "Student\tBela Student (stu_inv@edu.org)" in hod_mail["body"]
    assert "Request type\tStudent Invoice" in hod_mail["body"]
    assert "Route\tHOD then Instructor" in hod_mail["body"]
    assert "Attachment\tAttached: invoice.docx" in hod_mail["body"]
    assert "Student message" not in hod_mail["body"]
    assert "Message" not in (hod_mail["html_body"] or "")

    approve = client.post(
        f"/api/v1/invoices/applications/{app_id}/approve", headers=hod_headers
    )
    assert approve.status_code == 200, approve.text

    teacher_mail = next(m for m in sent if m["to"] == "teacher@edu.org")
    assert "The HOD approved the Student Invoice application from Bela Student (stu_inv@edu.org)." in teacher_mail["body"]
    assert "Attachment\tAttached: invoice.docx" in teacher_mail["body"]

    student_hod_mail = next(m for m in sent if m["to"] == "stu_inv@edu.org" and "HOD approved" in m["subject"])
    assert "attachment" not in student_hod_mail["subject"].lower()

    reject = client.post(
        f"/api/v1/invoices/applications/{app_id}/reject",
        headers=teacher_headers,
        json={"note": "Wrong form"},
    )
    assert reject.status_code == 200, reject.text
    rejected_mail = [m for m in sent if "rejected" in m["subject"]][-1]
    assert rejected_mail["to"] == "stu_inv@edu.org"
    assert "[URGENT]" not in rejected_mail["subject"]
    assert "The Instructor rejected the Student Invoice application from Bela Student (stu_inv@edu.org)." in rejected_mail["body"]
    assert "Rejection note\tWrong form" in rejected_mail["body"]
    assert "/invoices" in rejected_mail["body"]
    assert "Student message" not in rejected_mail["body"]

    db = sf()
    try:
        row = db.get(Application, app_id)
        assert row.note is None
        assert row.student_id == student_id
    finally:
        db.close()
