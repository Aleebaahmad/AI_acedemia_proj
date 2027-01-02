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
from app.models.invoices import (
    Application,
    ApplicationToken,
    Instructor,
    ResearchRequest,
    SupervisorRequest,
    SupervisorRequestToken,
)
from app.models.research import User
from app.services import approval_service, invoice_service, research_service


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


def test_fyp_role_parser_handles_single_combined_and_list():
    roles = approval_service.fyp_roles
    assert roles("supervisor") == {"supervisor"}
    assert roles("co_supervisor") == {"co_supervisor"}
    assert roles("Dr. Wrong") == set()
    assert roles(None) == set()
    # Whole role names only: Co-supervisor must not match Supervisor.
    assert "supervisor" not in roles("Co-supervisor")
    assert "co_supervisor" not in roles("Supervisor")
    assert roles("Supervisor / Co-supervisor") == {"supervisor", "co_supervisor"}
    assert roles("supervisor, co_supervisor") == {"supervisor", "co_supervisor"}
    assert roles("supervisor and co_supervisor") == {"supervisor", "co_supervisor"}
    assert roles("both") == {"supervisor", "co_supervisor"}
    assert roles(["supervisor", "co_supervisor"]) == {"supervisor", "co_supervisor"}
    assert roles('["supervisor", "co_supervisor"]') == {
        "supervisor",
        "co_supervisor",
    }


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
    co_id = _make_faculty(
        sf,
        name="Dr. Co",
        email="co@edu.org",
        role="teacher",
        instructor_type="co_supervisor",
    )
    _make_faculty(sf, name="Dr. Research Only", email="res@edu.org", role="teacher")
    headers = _login(client, "stu_fyp@edu.org")

    options = client.get("/api/v1/fyp-supervisor-requests/options", headers=headers)
    assert options.status_code == 200
    names = [row["name"] for row in options.json()["instructors"]]
    assert names == ["Dr. Fyp"]
    co_names = [row["name"] for row in options.json()["co_supervisors"]]
    assert co_names == ["Dr. Co"]
    assert "Dr. Fyp" not in co_names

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
        json={
            "route": "instructor_only",
            "instructor_id": research_id,
            "co_supervisor_id": co_id,
        },
    )
    assert bad.status_code == 400

    resp = client.post(
        "/api/v1/fyp-supervisor-requests",
        headers=headers,
        json={
            "route": "instructor_only",
            "supervisor_id": fyp_id,
            "co_supervisor_id": co_id,
        },
    )
    assert resp.status_code == 201, resp.text
    assert resp.json()["request_type"] == "fyp_supervisor"
    assert len(sent) == 2
    email = next(m for m in sent if m["to"] == "fyp@edu.org")
    assert email["to"] == "fyp@edu.org"
    assert "Student\tFyp Student (stu_fyp@edu.org)" in email["body"]
    assert "Request type\tFYP supervisor" in email["body"]
    assert "Route\t" in email["body"]
    assert "Student message" not in email["body"]
    assert "(No message)" not in email["body"]
    assert "Message" not in (email["html_body"] or "")
    assert "Supervisor\tDr. Fyp" in email["body"]
    assert "Co-supervisor\tDr. Co" in email["body"]
    assert "Your role\tSupervisor" in email["body"]
    co_mail = next(m for m in sent if m["to"] == "co@edu.org")
    assert "Supervisor\tDr. Fyp" in co_mail["body"]
    assert "Your role\tCo-supervisor" in co_mail["body"]

    # Research module does not return FYP requests.
    listed = client.get("/api/v1/research-requests", headers=headers)
    assert listed.status_code == 200
    assert listed.json() == []


def test_fyp_request_hides_and_blocks_non_supervisor_faculty(env):
    client, sf, sent = env
    student_id = _make_user(sf, "stu_sup@edu.org", "Sup Student", "student")
    supervisor_id = _make_faculty(
        sf,
        name="Dr. Supervisor",
        email="sup@edu.org",
        role="teacher",
        instructor_type="supervisor",
    )
    co_id = _make_faculty(
        sf,
        name="Dr. Co",
        email="co@edu.org",
        role="teacher",
        instructor_type="co_supervisor",
    )
    other_id = _make_faculty(
        sf, name="Dr. Other", email="other@edu.org", role="teacher", instructor_type=None
    )
    hod_id = _make_faculty(
        sf,
        name="Dr. Hod",
        email="hod@edu.org",
        role="hod",
        instructor_type="supervisor",
    )
    both_id = _make_faculty(
        sf,
        name="Dr. Both",
        email="both@edu.org",
        role="teacher",
        instructor_type="Supervisor / Co-supervisor",
    )
    list_id = _make_faculty(
        sf,
        name="Dr. List",
        email="list@edu.org",
        role="teacher",
        instructor_type='["supervisor", "co_supervisor"]',
    )
    headers = _login(client, "stu_sup@edu.org")

    options = client.get("/api/v1/fyp-supervisor-requests/options", headers=headers)
    assert options.status_code == 200
    names = {row["name"] for row in options.json()["instructors"]}
    assert names == {"Dr. Supervisor", "Dr. Hod", "Dr. Both", "Dr. List"}
    assert {row["name"] for row in options.json()["hods"]} == {"Dr. Hod"}
    co_names = {row["name"] for row in options.json()["co_supervisors"]}
    assert co_names == {"Dr. Co", "Dr. Both", "Dr. List"}
    # Supervisor-only and co-supervisor-only faculty stay out of the other list.
    assert "Dr. Supervisor" not in co_names
    assert "Dr. Hod" not in co_names
    assert "Dr. Co" not in names

    clear_error = (
        "Only faculty with the FYP role Supervisor can be selected for an "
        "FYP supervisor request."
    )
    for bad_id in (co_id, other_id):
        resp = client.post(
            "/api/v1/fyp-supervisor-requests",
            headers=headers,
            json={
                "route": "instructor_only",
                "instructor_id": bad_id,
                "co_supervisor_id": co_id,
            },
        )
        assert resp.status_code == 400
        assert resp.json()["detail"] == clear_error

    # Non-co-supervisor faculty is rejected in the co-supervisor slot.
    co_error = (
        "Only faculty with the FYP role Co-supervisor can be selected as a "
        "co-supervisor."
    )
    for bad_id in (other_id, supervisor_id, hod_id):
        bad_co = client.post(
            "/api/v1/fyp-supervisor-requests",
            headers=headers,
            json={
                "route": "instructor_only",
                "supervisor_id": supervisor_id,
                "co_supervisor_id": bad_id,
            },
        )
        assert bad_co.status_code == 400
        assert bad_co.json()["detail"] == co_error
    assert sent == []

    # Same person in both slots is rejected.
    same = client.post(
        "/api/v1/fyp-supervisor-requests",
        headers=headers,
        json={
            "route": "instructor_only",
            "supervisor_id": both_id,
            "co_supervisor_id": both_id,
        },
    )
    assert same.status_code == 400
    assert same.json()["detail"] == "The supervisor and co-supervisor must be different people."

    # Co-supervisor is required.
    no_co = client.post(
        "/api/v1/fyp-supervisor-requests",
        headers=headers,
        json={"route": "instructor_only", "supervisor_id": supervisor_id},
    )
    assert no_co.status_code == 400
    assert sent == []

    # Duplicate check already covered above; no request was saved.
    assert sent == []

    # The HOD route is no longer accepted for FYP requests.
    route_error = (
        "FYP supervisor requests use the supervisor-only route only. "
        "The HOD route is not accepted."
    )
    for bad_route in (
        "hod_then_instructor",
        "hod_then_supervisor",
        "hod_only",
        "supervisor_only",
    ):
        bad_route_resp = client.post(
            "/api/v1/fyp-supervisor-requests",
            headers=headers,
            json={
                "route": bad_route,
                "instructor_id": supervisor_id,
                "hod_id": hod_id,
            },
        )
        assert bad_route_resp.status_code == 400, bad_route_resp.text
        assert bad_route_resp.json()["detail"] == route_error
    assert sent == []

    # Faculty with both roles can be picked in either slot.
    ok = client.post(
        "/api/v1/fyp-supervisor-requests",
        headers=headers,
        json={
            "route": "instructor_only",
            "supervisor_id": both_id,
            "co_supervisor_id": list_id,
        },
    )
    assert ok.status_code == 201, ok.text
    assert ok.json()["route"] == "instructor_only"
    assert ok.json()["status"] == "Pending at Instructor"
    assert len(sent) == 2

    # The HOD is a supervisor and can be picked as a normal supervisor.
    ok_hod = client.post(
        "/api/v1/fyp-supervisor-requests",
        headers=headers,
        json={
            "route": "instructor_only",
            "supervisor_id": hod_id,
            "co_supervisor_id": co_id,
        },
    )
    assert ok_hod.status_code == 201, ok_hod.text
    assert ok_hod.json()["status"] == "Pending at Instructor"
    assert ok_hod.json()["hod_id"] is None

    # Old saved HOD-route requests still show in the student's past list.
    db = sf()
    try:
        from datetime import datetime, timezone

        old = SupervisorRequest(
            student_id=student_id,
            request_type="fyp_supervisor",
            route="hod_then_instructor",
            instructor_id=supervisor_id,
            hod_id=hod_id,
            status="Pending at HOD",
            message="",
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        db.add(old)
        db.commit()
    finally:
        db.close()
    listed = client.get("/api/v1/fyp-supervisor-requests", headers=headers)
    assert listed.status_code == 200
    routes = {row["route"] for row in listed.json()}
    assert "hod_then_instructor" in routes
    assert "instructor_only" in routes


def _request_tokens(sf, request_id):
    db = sf()
    try:
        rows = (
            db.query(SupervisorRequestToken)
            .filter(SupervisorRequestToken.request_id == request_id)
            .all()
        )
        return {row.step: row for row in rows}
    finally:
        db.close()


def _dual_fyp_setup(sf):
    _make_user(sf, "dual_stu@edu.org", "Dual Student", "student")
    sup_user = _make_user(sf, "dual_sup@edu.org", "Dr. Supervisor", "instructor")
    co_user = _make_user(sf, "dual_co@edu.org", "Dr. Co", "instructor")
    sup_id = _make_faculty(
        sf,
        user_id=sup_user,
        name="Dr. Supervisor",
        email="dual_sup@edu.org",
        role="teacher",
        instructor_type="supervisor",
    )
    co_id = _make_faculty(
        sf,
        user_id=co_user,
        name="Dr. Co",
        email="dual_co@edu.org",
        role="teacher",
        instructor_type="co_supervisor",
    )
    return sup_id, co_id


def test_fyp_dual_request_tokens_and_student_approved_email(env):
    client, sf, sent = env
    sup_id, co_id = _dual_fyp_setup(sf)
    headers = _login(client, "dual_stu@edu.org")
    sup_headers = _login(client, "dual_sup@edu.org")
    co_headers = _login(client, "dual_co@edu.org")

    resp = client.post(
        "/api/v1/fyp-supervisor-requests",
        headers=headers,
        json={"route": "instructor_only", "supervisor_id": sup_id, "co_supervisor_id": co_id},
    )
    assert resp.status_code == 201, resp.text
    req_id = resp.json()["id"]
    # Both emails sent at create.
    assert len(sent) == 2
    assert {m["to"] for m in sent} == {"dual_sup@edu.org", "dual_co@edu.org"}

    tokens = _request_tokens(sf, req_id)
    assert set(tokens) == {"supervisor", "co_supervisor"}
    assert tokens["supervisor"].used is False
    assert tokens["co_supervisor"].used is False

    # Approval panel: supervisor sees only their own item with the role.
    sup_panel = client.get("/api/v1/approvals/pending", headers=sup_headers)
    assert sup_panel.status_code == 200
    sup_items = [it for it in sup_panel.json() if it["id"] == req_id]
    assert len(sup_items) == 1
    assert sup_items[0]["approver_role"] == "Supervisor"
    co_panel = client.get("/api/v1/approvals/pending", headers=co_headers)
    assert co_panel.status_code == 200
    co_items = [it for it in co_panel.json() if it["id"] == req_id]
    assert len(co_items) == 1
    assert co_items[0]["approver_role"] == "Co-supervisor"

    # Supervisor approves: request stays pending, no student email yet.
    sup_approve = client.post(
        f"/api/v1/invoices/action/{tokens['supervisor'].token}/approve"
    )
    assert sup_approve.status_code == 200, sup_approve.text
    assert sup_approve.json()["status"] == "Pending at Instructor"
    db = sf()
    try:
        row = db.get(SupervisorRequest, req_id)
        assert row.status == "Pending at Instructor"
        assert row.approved_by_instructor == sup_id
        assert row.approved_by_co_supervisor is None
    finally:
        db.close()
    assert len(sent) == 2
    # Supervisor token is single-use.
    reuse = client.post(f"/api/v1/invoices/action/{tokens['supervisor'].token}/approve")
    assert reuse.status_code == 400

    # Co-supervisor approves: now Approved and student gets an email.
    co_approve = client.post(
        f"/api/v1/invoices/action/{tokens['co_supervisor'].token}/approve"
    )
    assert co_approve.status_code == 200, co_approve.text
    assert co_approve.json()["status"] == "Approved"
    db = sf()
    try:
        row = db.get(SupervisorRequest, req_id)
        assert row.status == "Approved"
        assert row.approved_by_co_supervisor == co_id
    finally:
        db.close()
    student_mail = sent[-1]
    assert student_mail["to"] == "dual_stu@edu.org"
    assert student_mail["subject"] == "AcademiaIQ: Your supervisor request was approved"
    assert "[URGENT]" not in student_mail["subject"]
    assert (
        "The Supervisor and Co-supervisor approved the FYP supervisor request from Dual Student (dual_stu@edu.org)."
        in student_mail["body"]
    )
    assert "/fyp-supervisor-request" in student_mail["body"]
    co_reuse = client.post(
        f"/api/v1/invoices/action/{tokens['co_supervisor'].token}/approve"
    )
    assert co_reuse.status_code == 400


def test_fyp_dual_reject_stops_other_token_and_emails_student(env):
    client, sf, sent = env
    sup_id, co_id = _dual_fyp_setup(sf)
    headers = _login(client, "dual_stu@edu.org")
    resp = client.post(
        "/api/v1/fyp-supervisor-requests",
        headers=headers,
        json={"route": "instructor_only", "supervisor_id": sup_id, "co_supervisor_id": co_id},
    )
    assert resp.status_code == 201, resp.text
    req_id = resp.json()["id"]
    tokens = _request_tokens(sf, req_id)

    reject = client.post(
        f"/api/v1/invoices/action/{tokens['co_supervisor'].token}/reject",
        json={"note": "Topic is taken"},
    )
    assert reject.status_code == 200, reject.text
    assert reject.json()["status"] == "Rejected"
    db = sf()
    try:
        row = db.get(SupervisorRequest, req_id)
        assert row.status == "Rejected"
        assert row.rejected_by == co_id
        assert row.rejection_note == "Topic is taken"
    finally:
        db.close()
    # Supervisor token stops working after the co-supervisor rejects.
    sup_after = client.post(
        f"/api/v1/invoices/action/{tokens['supervisor'].token}/approve"
    )
    assert sup_after.status_code == 400
    rejected_mail = sent[-1]
    assert rejected_mail["to"] == "dual_stu@edu.org"
    assert rejected_mail["subject"] == "AcademiaIQ: Your supervisor request was rejected"
    assert "[URGENT]" not in rejected_mail["subject"]
    assert (
        "The Co-supervisor rejected the FYP supervisor request from Dual Student (dual_stu@edu.org)."
        in rejected_mail["body"]
    )
    assert "Rejected by\tCo-supervisor: Dr. Co" in rejected_mail["body"]
    assert "Rejection note\tTopic is taken" in rejected_mail["body"]


def test_fyp_dual_request_rolls_back_when_an_email_fails(env, monkeypatch):
    client, sf, sent = env
    sup_id, co_id = _dual_fyp_setup(sf)
    headers = _login(client, "dual_stu@edu.org")
    calls = []

    def fail_second(to_email, subject, body, **kwargs):
        calls.append(to_email)
        if len(calls) == 2:
            raise RuntimeError("SMTP down")

    monkeypatch.setattr(invoice_service, "send_email", fail_second)
    resp = client.post(
        "/api/v1/fyp-supervisor-requests",
        headers=headers,
        json={"route": "instructor_only", "supervisor_id": sup_id, "co_supervisor_id": co_id},
    )
    assert resp.status_code == 502
    db = sf()
    try:
        assert db.query(SupervisorRequest).count() == 0
        assert db.query(SupervisorRequestToken).count() == 0
    finally:
        db.close()


def test_fyp_old_rows_without_co_supervisor_still_load(env):
    client, sf, _ = env
    student_id = _make_user(sf, "old_stu@edu.org", "Old Student", "student")
    sup_id = _make_faculty(
        sf,
        name="Dr. Old",
        email="old_sup@edu.org",
        role="teacher",
        instructor_type="supervisor",
    )
    db = sf()
    try:
        from datetime import datetime, timezone

        db.add(
            SupervisorRequest(
                student_id=student_id,
                request_type="fyp_supervisor",
                route="instructor_only",
                instructor_id=sup_id,
                co_supervisor_id=None,
                status="Pending at Instructor",
                message="",
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
            )
        )
        db.commit()
    finally:
        db.close()
    headers = _login(client, "old_stu@edu.org")
    listed = client.get("/api/v1/fyp-supervisor-requests", headers=headers)
    assert listed.status_code == 200, listed.text
    rows = listed.json()
    assert len(rows) == 1
    assert rows[0]["status"] == "Pending at Instructor"
    assert rows[0]["co_supervisor_name"] is None
    assert rows[0]["co_supervisor_approved"] is False


def test_student_voice_menu_route_and_api_are_gone(env):
    client, _, _ = env
    for method, path in (
        ("GET", "/api/v1/feedback"),
        ("POST", "/api/v1/feedback"),
        ("GET", "/api/v1/feedback/analytics"),
        ("GET", "/api/v1/feedback/coordinator/analytics"),
    ):
        assert client.request(method, path).status_code == 404

    frontend_src = Path(__file__).resolve().parents[2] / "frontend" / "src"
    assert not (frontend_src / "pages" / "FeedbackPage.jsx").exists()
    app_source = (frontend_src / "App.jsx").read_text(encoding="utf-8")
    layout_source = (frontend_src / "components" / "Layout.jsx").read_text(encoding="utf-8")
    api_source = (frontend_src / "services" / "api.js").read_text(encoding="utf-8")
    assert "FeedbackPage" not in app_source
    assert '"/feedback"' not in app_source
    assert "Student Voice" not in layout_source
    assert "/feedback" not in layout_source
    assert "/api/v1/feedback" not in api_source



def test_fyp_request_page_has_no_faculty_table_or_route_dropdown():
    frontend_src = Path(__file__).resolve().parents[2] / "frontend" / "src"
    page = (frontend_src / "pages" / "SupervisorRequestsPage.jsx").read_text(encoding="utf-8")
    assert "FYP Faculty List" not in page
    assert "Approval route" not in page
    assert "request-route" not in page
    assert "roleFilter" not in page
    assert "areaFilter" not in page
    assert "filteredFaculty" not in page
    assert "hods" not in page
    assert "hod_then_instructor" not in page
    assert "hod_id:" not in page
    assert "request-hod" not in page
    assert "request-co-supervisor" in page
    assert "request-supervisor" in page
    assert "faculty-search" not in page
    assert "faculty-role" not in page
    assert "faculty-area" not in page
    assert (
        "Send one request to a supervisor and a co-supervisor at the same time. Both must approve."
        in page
    )
    assert 'route: "instructor_only"' in page
    assert "co_supervisor_id" in page

    app_source = (frontend_src / "App.jsx").read_text(encoding="utf-8")
    assert '"/fyp-faculty"' in app_source
    faculty_page = frontend_src / "pages" / "FypFacultyPage.jsx"
    assert faculty_page.exists()
    faculty_source = faculty_page.read_text(encoding="utf-8")
    assert "facultyApi" in faculty_source
    assert "FYP Faculty" in faculty_source

    api_source = (frontend_src / "services" / "api.js").read_text(encoding="utf-8")
    assert "facultyApi" in api_source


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


def _invoice_upload(client, headers, text, route):
    return client.post(
        "/api/v1/invoices/submit",
        headers=headers,
        data={"route": route},
        files={
            "file": (
                "application.docx",
                _docx(text),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )


def _invoice_token(sf, application_id, step):
    db = sf()
    try:
        row = (
            db.query(ApplicationToken)
            .filter(
                ApplicationToken.application_id == application_id,
                ApplicationToken.step == step,
                ApplicationToken.used == False,  # noqa: E712
            )
            .first()
        )
        return row.token if row else None
    finally:
        db.close()


def _invoice_faculty(sf):
    """Create HOD Ayesha Malik, Dr. Hina, and Zoia Tariq with real emails."""
    hod_id = _make_faculty(
        sf,
        name="Ms. Ayesha Malik",
        email="zoyarabailce@gmail.com",
        role="hod",
        instructor_type="supervisor",
    )
    hina_id = _make_faculty(
        sf,
        name="Dr. Hina",
        email="abeeha.ameer45@gmail.com",
        role="teacher",
        instructor_type="supervisor",
    )
    zoia_id = _make_faculty(
        sf,
        name="Zoia Tariq",
        email="zoiastrol@gmail.com",
        role="teacher",
        instructor_type="co_supervisor",
    )
    return hod_id, hina_id, zoia_id


def test_invoice_hod_then_instructor_uses_matched_hina_not_zoia(env):
    client, sf, sent = env
    _make_user(sf, "stu_match@edu.org", "Ali Student", "student")
    hod_id, hina_id, zoia_id = _invoice_faculty(sf)
    headers = _login(client, "stu_match@edu.org")
    # The addressed instructor is Dr. Hina. Zoia Tariq is mentioned later in
    # the body as the course teacher, so the matcher must not pick her.
    text = (
        "To,\nMs. Ayesha Malik,\nHead of Department (HOD),\n"
        "Through / Forwarded to:\n"
        "Dr. Hina, Course Instructor, Department of Computer Engineering.\n"
        "Subject: Attendance shortage for the course taught by Ms. Zoia Tariq.\n"
        "I request you to forward my application to Ms. Zoia Tariq."
    )
    resp = _invoice_upload(client, headers, text, "hod_then_instructor")
    assert resp.status_code == 201, resp.text
    app_id = resp.json()["id"]
    assert resp.json()["hod_name"] == "Ms. Ayesha Malik"
    assert resp.json()["teacher_name"] == "Dr. Hina"
    assert len(sent) == 1
    assert sent[0]["to"] == "zoyarabailce@gmail.com"
    assert "zoiastrol@gmail.com" not in [m["to"] for m in sent]
    db = sf()
    try:
        row = db.get(Application, app_id)
        assert row.recipient_id == hod_id
        assert row.teacher_id == hina_id
        assert row.teacher_id != zoia_id
    finally:
        db.close()

    # HOD approval sends the second email to the matched instructor only.
    hod_token = _invoice_token(sf, app_id, "hod")
    approved = client.post(f"/api/v1/invoices/action/{hod_token}/approve")
    assert approved.status_code == 200, approved.text
    # Next email is the instructor approval email, then the student update.
    assert sent[1]["to"] == "abeeha.ameer45@gmail.com"
    assert "Dear Dr. Hina," in sent[1]["body"]
    assert all(m["to"] != "zoiastrol@gmail.com" for m in sent)


def test_invoice_zoia_tariq_instructor_goes_to_zoia(env):
    client, sf, sent = env
    _make_user(sf, "stu_zoia@edu.org", "Zoia Student", "student")
    _invoice_faculty(sf)
    headers = _login(client, "stu_zoia@edu.org")
    resp = _invoice_upload(
        client, headers, "Addressed to Zoia Tariq.", "instructor_only"
    )
    assert resp.status_code == 201, resp.text
    assert resp.json()["teacher_name"] == "Zoia Tariq"
    assert len(sent) == 1
    assert sent[0]["to"] == "zoiastrol@gmail.com"
    assert "Dear Zoia Tariq," in sent[0]["body"]


def test_invoice_unknown_instructor_is_blocked_with_no_email(env):
    client, sf, sent = env
    _make_user(sf, "stu_unknown@edu.org", "Unknown Student", "student")
    _invoice_faculty(sf)
    headers = _login(client, "stu_unknown@edu.org")
    resp = _invoice_upload(
        client, headers, "Addressed to Dr. Unknown Teacher.", "instructor_only"
    )
    assert resp.status_code == 400
    assert resp.json()["detail"] == (
        "Your application must include the full name of the instructor it is addressed to."
    )
    assert sent == []
    db = sf()
    try:
        assert db.query(Application).count() == 0
    finally:
        db.close()


def test_invoice_instructor_and_hod_without_email_are_blocked(env):
    client, sf, sent = env
    _make_user(sf, "stu_nomail@edu.org", "NoMail Student", "student")
    _make_faculty(
        sf,
        name="Dr. No Mail",
        email=None,
        role="teacher",
        instructor_type="supervisor",
    )
    _make_faculty(
        sf,
        name="Ms. No Mail HOD",
        email=None,
        role="hod",
        instructor_type="supervisor",
    )
    headers = _login(client, "stu_nomail@edu.org")
    message = "This faculty member has no email address yet. Ask the administrator to add it."

    instructor_resp = _invoice_upload(
        client, headers, "Addressed to Dr. No Mail.", "instructor_only"
    )
    assert instructor_resp.status_code == 400
    assert instructor_resp.json()["detail"] == message
    assert sent == []

    hod_resp = _invoice_upload(
        client, headers, "Addressed to Ms. No Mail HOD.", "hod_only"
    )
    assert hod_resp.status_code == 400
    assert hod_resp.json()["detail"] == message
    assert sent == []


def test_invoice_hod_step_uses_matched_hod_and_routes_send_in_order(env):
    client, sf, sent = env
    _make_user(sf, "stu_routes@edu.org", "Route Student", "student")
    _invoice_faculty(sf)
    second_hod_id = _make_faculty(
        sf,
        name="Dr. Second HOD",
        email="second.hod@edu.org",
        role="hod",
        instructor_type="supervisor",
    )
    headers = _login(client, "stu_routes@edu.org")

    # HOD only: email goes to the matched HOD and nowhere else.
    hod_only = _invoice_upload(
        client,
        headers,
        "To,\nDr. Second HOD,\nHead of Department (HOD).\n"
        "Addressed to Dr. Hina.",
        "hod_only",
    )
    assert hod_only.status_code == 201, hod_only.text
    assert hod_only.json()["hod_name"] == "Dr. Second HOD"
    assert len(sent) == 1
    assert sent[0]["to"] == "second.hod@edu.org"
    # Approving the HOD-only request sends no instructor email.
    hod_token = _invoice_token(sf, hod_only.json()["id"], "hod")
    approve_hod_only = client.post(f"/api/v1/invoices/action/{hod_token}/approve")
    assert approve_hod_only.status_code == 200, approve_hod_only.text
    assert approve_hod_only.json()["status"] == "Approved"
    approver_emails = [m["to"] for m in sent if m["to"] != "stu_routes@edu.org"]
    assert approver_emails == ["second.hod@edu.org"]
    assert "abeeha.ameer45@gmail.com" not in approver_emails
    assert "zoiastrol@gmail.com" not in approver_emails

    # Instructor only: email goes straight to the matched instructor.
    sent.clear()
    instructor_only = _invoice_upload(
        client, headers, "Addressed to Dr. Hina.", "instructor_only"
    )
    assert instructor_only.status_code == 201, instructor_only.text
    assert len(sent) == 1
    assert sent[0]["to"] == "abeeha.ameer45@gmail.com"

    # HOD then Instructor: HOD first, then the matched instructor on approval.
    sent.clear()
    both = _invoice_upload(
        client,
        headers,
        "To,\nMs. Ayesha Malik,\nHead of Department (HOD).\n"
        "Through / Forwarded to:\nDr. Hina, Course Instructor.",
        "hod_then_instructor",
    )
    assert both.status_code == 201, both.text
    both_id = both.json()["id"]
    assert len(sent) == 1
    assert sent[0]["to"] == "zoyarabailce@gmail.com"
    hod_token = _invoice_token(sf, both_id, "hod")
    approve_both = client.post(f"/api/v1/invoices/action/{hod_token}/approve")
    assert approve_both.status_code == 200, approve_both.text
    assert [m["to"] for m in sent[:2]] == [
        "zoyarabailce@gmail.com",
        "abeeha.ameer45@gmail.com",
    ]
    assert all(m["to"] != "zoiastrol@gmail.com" for m in sent)


def test_invoice_matcher_prefers_longer_full_name_with_word_boundaries(env):
    client, sf, sent = env
    _make_user(sf, "stu_alias@edu.org", "Alias Student", "student")
    _make_faculty(
        sf, name="Dr. Ali", email="ali@edu.org", role="teacher", instructor_type="supervisor"
    )
    _make_faculty(
        sf,
        name="Dr. Alina",
        email="alina@edu.org",
        role="teacher",
        instructor_type="supervisor",
    )
    headers = _login(client, "stu_alias@edu.org")
    resp = _invoice_upload(
        client, headers, "Addressed to Dr. Alina.", "instructor_only"
    )
    assert resp.status_code == 201, resp.text
    assert resp.json()["teacher_name"] == "Dr. Alina"
    assert len(sent) == 1
    assert sent[0]["to"] == "alina@edu.org"

    # A short name must not match inside another word.
    sent.clear()
    unknown = _invoice_upload(
        client, headers, "Addressed to Dr. Alinax.", "instructor_only"
    )
    assert unknown.status_code == 400
    assert sent == []
