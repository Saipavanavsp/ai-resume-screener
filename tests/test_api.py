"""End-to-end API tests (background processing runs synchronously)."""
import pytest
from fastapi.testclient import TestClient

from app import pipeline

from .conftest import JOB, make_pdf


@pytest.fixture
def client(settings_env, monkeypatch):
    monkeypatch.setattr(pipeline, "submit", pipeline.process_candidate)  # run inline
    from app.api.main import app

    with TestClient(app) as c:
        yield c


def _create_job(client, **overrides):
    body = {"title": JOB["title"], "description": JOB["description"], **overrides}
    r = client.post("/api/jobs", json=body)
    assert r.status_code == 201, r.text
    return r.json()


def test_health_reports_demo_mode(client):
    r = client.get("/api/health").json()
    assert r["status"] == "ok" and r["llm_mode"] == "demo"


def test_create_job_extracts_requirements(client):
    job = _create_job(client)
    assert {"Python", "PyTorch", "Docker"} <= set(job["required_skills"])
    assert job["min_years_experience"] == 3
    assert job["counts"]["completed"] == 0


def test_create_job_with_explicit_skills_normalises(client):
    job = _create_job(client, required_skills=["sklearn", "torch"], min_years_experience=1)
    assert job["required_skills"] == ["Scikit-learn", "PyTorch"]


def test_create_job_validation(client):
    assert client.post("/api/jobs", json={"title": "x", "description": "short"}).status_code == 422


def test_upload_screen_and_rank(client, resume_pdf):
    job = _create_job(client)
    junk = make_pdf("INVOICE #1\nTotal due: Rs 500\nBill to: Acme")
    weak = make_pdf("Rahul Kumar\nrahul@example.com\nSKILLS\nHTML, CSS\nEXPERIENCE\nWeb developer 1 year\nEDUCATION\nBSc")
    files = [
        ("files", ("strong.pdf", resume_pdf, "application/pdf")),
        ("files", ("weak.pdf", weak, "application/pdf")),
        ("files", ("invoice.pdf", junk, "application/pdf")),
        ("files", ("../../evil.pdf", b"not a pdf", "application/pdf")),
    ]
    r = client.post(f"/api/jobs/{job['id']}/resumes", files=files)
    assert r.status_code == 202
    results = r.json()
    assert [x["accepted"] for x in results] == [True, True, True, False]
    assert results[3]["file_name"] == "evil.pdf"  # path stripped

    cands = client.get(f"/api/jobs/{job['id']}/candidates").json()
    by_file = {c["file_name"]: c for c in cands}
    assert by_file["strong.pdf"]["status"] == "completed"
    assert by_file["invoice.pdf"]["status"] == "rejected"
    assert cands[0]["file_name"] == "strong.pdf"  # ranked first
    assert by_file["strong.pdf"]["final_score"] > by_file["weak.pdf"]["final_score"]

    detail = client.get(f"/api/candidates/{by_file['strong.pdf']['id']}").json()
    assert detail["result"]["score_breakdown"]["skills"]["matched"]
    assert detail["result"]["analysis"]["summary"]

    counts = client.get(f"/api/jobs/{job['id']}").json()["counts"]
    assert counts["completed"] == 2 and counts["rejected"] == 1

    csv_text = client.get(f"/api/jobs/{job['id']}/export.csv").text
    assert csv_text.splitlines()[0].startswith("rank,name")
    assert len(csv_text.strip().splitlines()) == 3


def test_unreadable_pdf_is_marked_failed_and_retryable(client):
    job = _create_job(client)
    r = client.post(f"/api/jobs/{job['id']}/resumes",
                    files=[("files", ("broken.pdf", b"%PDF-1.4 broken", "application/pdf"))])
    cid = r.json()[0]["candidate_id"]
    cand = client.get(f"/api/candidates/{cid}").json()
    assert cand["status"] == "failed" and "PDF" in cand["error"]
    assert client.post(f"/api/candidates/{cid}/retry").json()["status"] in ("failed", "queued")


def test_status_filter_and_404s(client, resume_pdf):
    job = _create_job(client)
    client.post(f"/api/jobs/{job['id']}/resumes", files=[("files", ("a.pdf", resume_pdf, "application/pdf"))])
    assert len(client.get(f"/api/jobs/{job['id']}/candidates?status=rejected").json()) == 0
    assert len(client.get(f"/api/jobs/{job['id']}/candidates?status=completed").json()) == 1
    assert client.get("/api/jobs/999").status_code == 404
    assert client.get("/api/candidates/999").status_code == 404


def test_delete_job_removes_files(client, resume_pdf, tmp_path):
    job = _create_job(client)
    client.post(f"/api/jobs/{job['id']}/resumes", files=[("files", ("a.pdf", resume_pdf, "application/pdf"))])
    assert list((tmp_path / "uploads").glob("*.pdf"))
    assert client.delete(f"/api/jobs/{job['id']}").status_code == 204
    assert not list((tmp_path / "uploads").glob("*.pdf"))
    assert client.get(f"/api/jobs/{job['id']}").status_code == 404
