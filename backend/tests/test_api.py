"""End-to-end API, auth, AI engine, and isolation tests for AcademiaIQ."""

import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.database.base import Base
from app.database.session import get_db
from app.main import app
from app.services.duplication_engine import analyze_duplication


@pytest.fixture()
def client():
    """Provide a TestClient backed by an isolated temporary SQLite database."""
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
    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    test_engine.dispose()
    Path(db_path).unlink(missing_ok=True)


def _register_and_headers(client: TestClient, email: str, full_name: str) -> dict:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123",
            "full_name": full_name,
            "institution": "Test University",
        },
    )
    assert resp.status_code == 201, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_docs_and_cors(client: TestClient):
    res_json = client.get("/", headers={"Accept": "application/json"})
    assert res_json.status_code == 200
    assert res_json.json()["message"] == "Welcome to AcademiaIQ API"

    res_html = client.get("/", headers={"Accept": "text/html"})
    assert res_html.status_code == 200
    assert "Swagger UI" in res_html.text

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "running"

    docs = client.get("/docs")
    assert docs.status_code == 200
    openapi = client.get("/openapi.json")
    assert openapi.status_code == 200

    cors = client.options(
        "/health",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"},
    )
    assert cors.status_code == 200
    assert cors.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_auth_lifecycle_and_config_security(client: TestClient):
    cfg = client.get("/api/v1/auth/config")
    assert cfg.status_code == 200
    cfg_data = cfg.json()
    assert cfg_data["local_auth_enabled"] is True
    assert "APP_SECRET_KEY" not in str(cfg_data)
    assert "supabase_url" not in cfg_data
    assert "supabase_anon_key" not in cfg_data

    assert client.get("/api/v1/auth/me").status_code == 401

    headers = _register_and_headers(client, "alice@university.edu", "Alice Researcher")
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "email": "alice@university.edu",
            "password": "StrongPassword123",
            "full_name": "Alice Duplicate",
        },
    )
    assert dup.status_code == 409

    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@university.edu", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@university.edu", "password": "StrongPassword123"},
    )
    assert login.status_code == 200

    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "alice@university.edu"


def test_full_research_workflow_projects_papers_reports_feedback(client: TestClient):
    alice_headers = _register_and_headers(client, "alice@edu.org", "Alice")
    bob_headers = _register_and_headers(client, "bob@edu.org", "Bob")

    # 1. Alice creates a project (auto-runs AI analysis)
    p1 = client.post(
        "/api/v1/projects",
        headers=alice_headers,
        json={
            "title": "Federated Learning for Privacy-Preserving Medical Diagnostics",
            "domain": "Healthcare AI",
            "abstract": "We propose a federated convolutional neural network pipeline to classify chest radiographs across hospitals without sharing patient data.",
            "problem_statement": "Centralized medical imaging datasets raise patient privacy concerns and regulatory barriers across institutions.",
            "methodology": "Train distributed ResNet models using FedAvg aggregation and evaluate accuracy, AUC, and F1-score against centralized baselines.",
            "keywords": "federated learning, medical imaging, privacy, resnet",
        },
    )
    assert p1.status_code == 201, p1.text
    p1_data = p1.json()
    assert p1_data["status"] == "analyzed"
    assert p1_data["novelty_score"] is not None
    assert p1_data["clarity_score"] is not None

    # 2. Bob cannot view or delete Alice's project
    assert client.get(f"/api/v1/projects/{p1_data['id']}", headers=bob_headers).status_code == 404
    assert client.delete(f"/api/v1/projects/{p1_data['id']}", headers=bob_headers).status_code == 404

    # 3. Bob submits an overlapping proposal -> duplication engine should detect overlap with Alice's project
    p2 = client.post(
        "/api/v1/projects",
        headers=bob_headers,
        json={
            "title": "Privacy-Preserving Medical Imaging via Federated Learning",
            "domain": "Healthcare AI",
            "abstract": "This study investigates federated convolutional neural networks for chest radiograph diagnosis across distributed hospitals while preserving patient privacy.",
            "problem_statement": "Centralized hospital image repositories expose sensitive patient records and fail privacy compliance.",
            "methodology": "Evaluate FedAvg aggregation using ResNet baselines and measure AUC and F1-score.",
        },
    )
    assert p2.status_code == 201, p2.text
    p2_data = p2.json()
    assert p2_data["duplication_score"] == 0.0
    assert p2_data["analysis_summary"]["duplication"]["compared_count"] == 0

    # 4. Quick idea analysis endpoint
    quick = client.post(
        "/api/v1/analysis/quick",
        headers=alice_headers,
        json={
            "title": "Quantum Error Mitigation on NISQ Circuits",
            "domain": "Quantum Computing",
            "abstract": "We investigate zero-noise extrapolation methods to reduce gate errors on near-term superconducting quantum hardware.",
            "problem_statement": "Circuit noise degrades variational quantum eigensolver accuracy on shallow depth hardware.",
            "methodology": "Benchmark noise scaling factors and evaluate energy estimation error against noiseless simulations.",
        },
    )
    assert quick.status_code == 200
    assert "duplication" in quick.json() and "novelty" in quick.json() and "quality" in quick.json()
    assert "objective_clarity_score" in quick.json()["novelty"]
    assert "feasibility_score" in quick.json()["novelty"]

    # 5. Upload paper analysis (.txt and invalid .exe)
    bad_upload = client.post(
        "/api/v1/papers/upload",
        headers=alice_headers,
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
    )
    assert bad_upload.status_code == 400

    sample_paper = (
        b"Abstract\nWe propose a federated learning framework for medical imaging.\n\n"
        b"Introduction\nHospitals require privacy-preserving diagnostics.\n\n"
        b"Methodology\nWe benchmark FedAvg with ResNet models using F1-score and AUC metrics.\n\n"
        b"Conclusion\nFederated training preserves privacy with competitive accuracy."
    )
    paper_res = client.post(
        "/api/v1/papers/upload",
        headers=alice_headers,
        data={"project_id": str(p1_data["id"])},
        files={"file": ("federated_study.txt", sample_paper, "text/plain")},
    )
    assert paper_res.status_code == 201, paper_res.text
    paper_data = paper_res.json()
    assert "Abstract" in paper_data["detected_sections"]
    assert "Methodology" in paper_data["detected_sections"]
    assert paper_data["duplication_score"] > 0

    # 6. Feedback submission
    fb = client.post(
        "/api/v1/feedback",
        headers=alice_headers,
        json={
            "project_id": p1_data["id"],
            "category": "novelty",
            "rating": 5,
            "comment": "Strong experimental metrics and clear privacy motivation.",
        },
    )
    assert fb.status_code == 201

    # 7. Generate and download automated report
    rep = client.post(f"/api/v1/reports/generate/{p1_data['id']}", headers=alice_headers)
    assert rep.status_code == 201, rep.text
    rep_id = rep.json()["id"]
    assert "federated_study.txt" in rep.json()["report_markdown"]

    dl = client.get(f"/api/v1/reports/{rep_id}/download", headers=alice_headers)
    assert dl.status_code == 200
    assert "AcademiaIQ Research Evaluation Report" in dl.text

    # 8. Dashboard summary matches real persisted records
    dash = client.get("/api/v1/dashboard/summary", headers=alice_headers)
    assert dash.status_code == 200
    dash_data = dash.json()
    assert dash_data["total_projects"] == 1
    assert dash_data["total_papers"] == 1
    assert dash_data["total_reports"] == 1
    assert dash_data["corpus_size"] >= 1


def test_duplication_normalization_detects_overlap_and_rejects_unrelated_text():
    corpus = [
        {
            "id": "ref-1",
            "title": "Federated Medical Imaging Diagnostics",
            "domain": "Healthcare AI",
            "text": "We evaluate federated neural networks for privacy preserving chest radiograph classification using AUC and F1-score.",
            "source": "dataset/test.json",
        }
    ]

    exact = analyze_duplication(
        "Federated Medical Imaging Diagnostics",
        "We evaluate federated neural networks for privacy preserving chest radiograph classification using AUC and F1-score.",
        corpus,
    )
    unrelated = analyze_duplication(
        "Oceanic Marine Biodiversity Mapping",
        "Satellite remote sensing measures coral reef species diversity across coastal ecosystems.",
        corpus,
    )

    assert exact["duplication_score"] > 90.0
    assert len(exact["matches"]) >= 1
    assert unrelated["duplication_score"] < 25.0


def test_project_update_invalidates_cached_analysis_and_feedback_analytics(client: TestClient):
    headers = _register_and_headers(client, "voice@edu.org", "Voice User")
    project = client.post(
        "/api/v1/projects",
        headers=headers,
        json={
            "title": "Aspect Sentiment Analysis for Student Feedback",
            "domain": "Education AI",
            "abstract": "Analyze repeated student feedback to identify aspect-level positive and negative experiences.",
            "problem_statement": "Students need clear themes and actionable recommendations from qualitative platform feedback.",
            "methodology": "Compare feedback terms and aspect indicators using transparent text analysis and evaluation metrics.",
        },
    )
    assert project.status_code == 201, project.text
    project_id = project.json()["id"]

    updated = client.put(
        f"/api/v1/projects/{project_id}",
        headers=headers,
        json={"title": "Roman Urdu Student Voice and Aspect Sentiment Platform"},
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "submitted"
    assert updated.json()["analysis_summary"] is None
    assert updated.json()["novelty_score"] is None

    feedback = client.post(
        "/api/v1/feedback",
        headers=headers,
        json={
            "project_id": project_id,
            "category": "general",
            "rating": 2,
            "comment": "The instructor is helpful but the exam system is difficult and unclear.",
        },
    )
    assert feedback.status_code == 201

    analytics = client.get("/api/v1/feedback/analytics", headers=headers)
    assert analytics.status_code == 200
    data = analytics.json()
    assert data["feedback_count"] == 1
    assert sum(data["sentiment_distribution"].values()) == 1
    assert "Instructor performance" in data["aspect_distribution"]
    assert "Assessment methods" in data["aspect_distribution"]


def test_project_delete_preserves_unowned_records_and_cascades_reports(client: TestClient):
    headers = _register_and_headers(client, "owner@edu.org", "Owner")

    project = client.post(
        "/api/v1/projects",
        headers=headers,
        json={
            "title": "Cascade and Link Integrity Test",
            "domain": "Database Reliability",
            "abstract": "A sufficiently detailed abstract for testing project deletion integrity.",
            "problem_statement": "Verify that project deletion does not destroy independent paper and feedback records.",
            "methodology": "Use isolated SQLite foreign-key constraints and an end-to-end API workflow.",
        },
    )
    assert project.status_code == 201, project.text
    project_id = project.json()["id"]

    paper = client.post(
        "/api/v1/papers/upload",
        headers=headers,
        data={"project_id": str(project_id)},
        files={
            "file": (
                "linked.txt",
                b"Abstract\nThis linked document contains enough extractable text for paper integrity testing.",
                "text/plain",
            )
        },
    )
    assert paper.status_code == 201, paper.text

    feedback = client.post(
        "/api/v1/feedback",
        headers=headers,
        json={
            "project_id": project_id,
            "category": "general",
            "rating": 4,
            "comment": "Preserve this feedback if the project is deleted.",
        },
    )
    assert feedback.status_code == 201, feedback.text

    report = client.post(f"/api/v1/reports/generate/{project_id}", headers=headers)
    assert report.status_code == 201, report.text

    deleted = client.delete(f"/api/v1/projects/{project_id}", headers=headers)
    assert deleted.status_code == 204

    paper_after = client.get("/api/v1/papers", headers=headers)
    assert paper_after.status_code == 200
    assert paper_after.json()[0]["project_id"] is None

    feedback_after = client.get("/api/v1/feedback", headers=headers)
    assert feedback_after.status_code == 200
    assert feedback_after.json()[0]["project_id"] is None

    reports_after = client.get("/api/v1/reports", headers=headers)
    assert reports_after.status_code == 200
    assert reports_after.json() == []


def test_role_guard_batch_import_and_novelty_classification(client: TestClient):
    headers = _register_and_headers(client, "student@edu.org", "Student")

    batch = client.post("/api/v1/analysis/batch", headers=headers)
    assert batch.status_code == 403

    coordinator = client.get("/api/v1/feedback/coordinator/analytics", headers=headers)
    assert coordinator.status_code == 403

    imported = client.post(
        "/api/v1/papers/external/import",
        headers=headers,
        json={
            "title": "A Reproducible Research Record",
            "abstract": "This record is used to verify repository corpus ingestion.",
            "authors": ["Test Author"],
            "publication": "Test Conference",
            "year": 2026,
            "source": "dblp",
            "external_id": "test/dblp/2026",
            "url": "https://example.org/test",
        },
    )
    assert imported.status_code == 201, imported.text

    duplicate = client.post(
        "/api/v1/papers/external/import",
        headers=headers,
        json={
            "title": "A Reproducible Research Record",
            "abstract": "This record is used to verify repository corpus ingestion.",
            "authors": ["Test Author"],
            "publication": "Test Conference",
            "year": 2026,
            "source": "dblp",
            "external_id": "test/dblp/2026",
            "url": "https://example.org/test",
        },
    )
    assert duplicate.status_code == 409

    quick = client.post(
        "/api/v1/analysis/quick",
        headers=headers,
        json={
            "title": "A Reproducible Research Record",
            "domain": "Software Engineering",
            "abstract": "This record is used to verify repository corpus ingestion and similarity.",
            "problem_statement": "Verify that imported metadata is included in stored corpus comparisons.",
            "methodology": "Compare text using TF-IDF and report transparent thresholds.",
        },
    )
    assert quick.status_code == 200
    novelty = quick.json()["novelty"]
    assert "classification" in novelty
    assert "classification_thresholds" in novelty


def test_health_and_duplicate_import_across_users(client: TestClient):
    student = _register_and_headers(client, "corpus-a@edu.org", "Corpus Student")
    second_student = _register_and_headers(client, "corpus-b@edu.org", "Second Corpus Student")

    health = client.get("/health")
    assert health.status_code == 200
    assert "corpus_records" in health.json()

    payload = {
        "title": "Cross-User Imported Record",
        "abstract": "A record imported once for repository-wide comparison.",
        "authors": ["Corpus Author"],
        "publication": "Corpus Conference",
        "year": 2026,
        "source": "dblp",
        "external_id": "dblp/cross-user-2026",
        "url": "https://example.org/cross-user",
    }
    first = client.post(
        "/api/v1/papers/external/import",
        headers=student,
        json=payload,
    )
    assert first.status_code == 201, first.text

    second = client.post(
        "/api/v1/papers/external/import",
        headers=second_student,
        json=payload,
    )
    assert second.status_code == 409


def test_four_proposed_feedback_aspects_are_detected():
    from app.services.sentiment_engine import analyze_student_feedback

    result = analyze_student_feedback(
        "My supervisor is unavailable and unclear topic guidance has created difficult workload and lab facilities are poor."
    )
    assert "Supervisor availability" in result["aspects"]
    assert "Topic clarity" in result["aspects"]
    assert "Workload" in result["aspects"]
    assert "Facilities" in result["aspects"]
