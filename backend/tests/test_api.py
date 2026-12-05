"""End-to-end API, auth, AI engine, and isolation tests for AcademiaIQ."""

import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.base import Base
from app.database.session import get_db
from app.main import app


@pytest.fixture()
def client():
    """Provide a TestClient backed by an isolated temporary SQLite database."""
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    test_engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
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
    assert p2_data["duplication_score"] > 20.0
    assert len(p2_data["analysis_summary"]["duplication"]["matches"]) >= 1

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
    assert dash_data["corpus_size"] >= 2
