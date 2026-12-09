"""Demo catalogue, two-sided matching and the job-board / talent-pool API."""
from collections import Counter

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app import pipeline
from app.seed.applicants import APPLICANTS
from app.seed.companies import COMPANIES
from app.seed.roles import QUOTAS, generate_roles
from app.services.matching import experience_fit, level_gate
from app.services.skills import SKILL_ALIASES

from .conftest import make_pdf


# ---------------------------------------------------------------- generator (no database)
def test_generator_shape_and_determinism():
    roles = generate_roles()
    assert len(roles) == 200
    assert len({r.company.name for r in roles}) == 60
    assert Counter(r.family.key for r in roles) == Counter(QUOTAS)
    assert [r.title for r in roles] == [r.title for r in generate_roles()]  # same every run
    assert len(COMPANIES) == 60 and len(APPLICANTS) == 20


def test_every_company_hires_in_its_primary_focus_and_titles_are_unique():
    roles = generate_roles()
    for c in COMPANIES:
        mine = [r for r in roles if r.company is c]
        assert len(mine) >= 2
        assert any(r.family.key == c.focus[0] for r in mine), c.name
        assert len({r.title for r in mine}) == len(mine), c.name


def test_role_skills_are_all_known_to_the_taxonomy():
    used = {s for r in generate_roles() for s in r.required_skills + r.nice_to_have_skills}
    assert used <= set(SKILL_ALIASES)


def test_requested_role_types_exist():
    titles = {r.title for r in generate_roles()}
    for needle in ["SDE I", "SDE II", "SDE III", "Forward Deployed", "Bitcoin", "Agentic AI", "Penetration",
                   "Full Stack", "Backend", "Cloud"]:
        assert any(needle in t for t in titles), needle


@pytest.mark.parametrize("years,lo,hi,expected", [
    (3, 2, 5, 1.0), (0, 5, 9, 0.0), (4, 5, 9, 0.8), (12, 0, 2, 0.0), (6, 2, 5, 0.85), (20, 12, None, 1.0),
])
def test_experience_fit(years, lo, hi, expected):
    assert experience_fit(years, lo, hi) == pytest.approx(expected)


@pytest.mark.parametrize("years,lo,hi,expected", [
    (12, 0, 2, 0.6), (7, 0, 2, 0.6), (6, 0, 2, 1.0), (0, 5, 9, 0.6), (3, 5, 9, 1.0), (30, 12, None, 1.0),
])
def test_level_gate(years, lo, hi, expected):
    assert level_gate(years, lo, hi) == expected


# ---------------------------------------------------------------- seeded database
@pytest.fixture
def seeded(settings_env, tmp_path, monkeypatch):
    monkeypatch.setenv("APPLICANT_DIR", str(tmp_path / "applicants"))
    from app.config import get_settings
    get_settings.cache_clear()
    from app.db import get_engine, init_db
    from app.seed.loader import seed_demo_data

    init_db()
    with Session(get_engine()) as s:
        result = seed_demo_data(s)
    return result


@pytest.fixture
def client(seeded, monkeypatch):
    monkeypatch.setattr(pipeline, "submit", pipeline.process_candidate)
    from app.api.main import app

    with TestClient(app) as c:
        yield c


def test_seed_writes_everything_and_is_idempotent(seeded, tmp_path):
    from app.db import Applicant, Company, Job, get_engine
    from app.seed.loader import seed_demo_data

    assert seeded.created and (seeded.companies, seeded.jobs, seeded.applicants) == (60, 200, 20)
    with Session(get_engine()) as s:
        assert len(s.exec(select(Company)).all()) == 60
        assert len(s.exec(select(Job)).all()) == 200
        apps = s.exec(select(Applicant)).all()
        assert len(apps) == 20 and all(a.resume_text and a.skills for a in apps)
        again = seed_demo_data(s)
    assert not again.created
    assert len(list((tmp_path / "applicants").glob("*.pdf"))) == 20


def test_every_applicant_matches_their_own_field(seeded):
    """The matcher's top 3 for each resume includes a role in the field the resume is written for."""
    from app.db import Applicant, Job, get_engine
    from app.services.matching import job_like, person_like, rank_jobs_for_people

    with Session(get_engine()) as s:
        jobs = {j.id: j for j in s.exec(select(Job)).all()}
        apps = s.exec(select(Applicant)).all()
        grid = rank_jobs_for_people([person_like(a) for a in apps], [job_like(j) for j in jobs.values()], 3)
        misses = [a.name for a in apps
                  if not any(jobs[m["job_id"]].category in a.profile["expected_categories"] for m in grid[a.id])]
    assert misses == []


def test_seniority_is_respected(seeded):
    """A fresher's best roles are entry level; a 12-year researcher's are senior."""
    from app.db import Applicant, Job, get_engine
    from app.services.matching import job_like, person_like, rank_jobs_for_person

    with Session(get_engine()) as s:
        jobs = {j.id: j for j in s.exec(select(Job)).all()}
        by_name = {a.name: a for a in s.exec(select(Applicant)).all()}
        jl = [job_like(j) for j in jobs.values()]
        fresher = rank_jobs_for_person(person_like(by_name["Aarav Mehta"]), jl, 5)
        senior = rank_jobs_for_person(person_like(by_name["Raghav Menon"]), jl, 5)
    assert all(jobs[m["job_id"]].level in ("Intern", "Junior") for m in fresher)
    assert all(jobs[m["job_id"]].level in ("Senior", "Staff", "Principal") for m in senior)


# ---------------------------------------------------------------- API
def test_job_board_filters(client):
    all_jobs = client.get("/api/jobs").json()
    assert len(all_jobs) == 200 and all(j["company"] for j in all_jobs)
    sec = client.get("/api/jobs", params={"category": "Cybersecurity"}).json()
    assert len(sec) == QUOTAS["security"] and {j["category"] for j in sec} == {"Cybersecurity"}
    assert all(j["level"] == "Senior" for j in client.get("/api/jobs", params={"level": "Senior"}).json())
    btc = client.get("/api/jobs", params={"q": "bitcoin"}).json()
    assert btc and all("bitcoin" in (j["title"] + " ".join(j["required_skills"])).lower() for j in btc)
    company_id = all_jobs[0]["company"]["id"]
    assert all(j["company"]["id"] == company_id
               for j in client.get("/api/jobs", params={"company_id": company_id}).json())


def test_companies_endpoint(client):
    companies = client.get("/api/companies").json()
    assert len(companies) == 60
    assert sum(c["open_roles"] for c in companies) == 200
    one = client.get(f"/api/companies/{companies[0]['id']}").json()
    assert one["name"] == companies[0]["name"] and one["categories"]
    assert client.get("/api/companies/9999").status_code == 404


def test_applicants_list_and_matches(client):
    apps = client.get("/api/applicants").json()
    assert len(apps) == 20 and all(len(a["top_matches"]) == 3 for a in apps)
    tanvi = next(a for a in apps if a["name"] == "Tanvi Joshi")
    assert tanvi["top_matches"][0]["job"]["category"] == "Agentic AI"

    matches = client.get(f"/api/applicants/{tanvi['id']}/matches", params={"limit": 50}).json()
    assert len(matches) == 50
    assert [m["score"] for m in matches] == sorted((m["score"] for m in matches), reverse=True)
    assert matches[0]["score"] == tanvi["top_matches"][0]["score"]  # same score on both pages
    only_sec = client.get(f"/api/applicants/{tanvi['id']}/matches", params={"category": "Cybersecurity"}).json()
    assert only_sec and {m["job"]["category"] for m in only_sec} == {"Cybersecurity"}

    detail = client.get(f"/api/applicants/{tanvi['id']}").json()
    assert "LangGraph" in detail["skills"] and detail["resume_text"]
    pdf = client.get(f"/api/applicants/{tanvi['id']}/resume.pdf")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")


def test_talent_pool_for_a_role_is_consistent_with_applicant_side(client):
    apps = client.get("/api/applicants").json()
    daniel = next(a for a in apps if a["name"] == "Daniel Fernandes")
    best = daniel["top_matches"][0]
    talent = client.get(f"/api/jobs/{best['job']['id']}/talent", params={"limit": 3}).json()
    assert talent[0]["applicant"]["name"] == "Daniel Fernandes"
    assert talent[0]["score"] == best["score"]


def test_screen_applicant_for_role_runs_pipeline_and_links(client):
    apps = client.get("/api/applicants").json()
    zoya = next(a for a in apps if a["name"] == "Zoya Khan")
    job_id = zoya["top_matches"][0]["job"]["id"]
    r = client.post(f"/api/jobs/{job_id}/applicants/{zoya['id']}/screen")
    assert r.status_code == 202
    cand = r.json()
    assert cand["applicant_id"] == zoya["id"] and cand["status"] == "completed" and cand["final_score"] > 50
    # idempotent: screening again returns the same candidate
    assert client.post(f"/api/jobs/{job_id}/applicants/{zoya['id']}/screen").json()["id"] == cand["id"]
    talent = client.get(f"/api/jobs/{job_id}/talent").json()
    assert any(t["candidate_id"] == cand["id"] for t in talent)
    # deleting the candidate's copy must not delete the applicant's own resume
    client.delete(f"/api/candidates/{cand['id']}")
    assert client.get(f"/api/applicants/{zoya['id']}/resume.pdf").status_code == 200


def test_upload_applicant_resume_and_reject_non_resume(client):
    resume = make_pdf("Neha Gupta\nneha.gupta@example.com\nSUMMARY\nCloud security engineer, 6 years experience.\n"
                      "SKILLS\nAWS, IAM, Cloud Security, Terraform, Kubernetes, Zero Trust\n"
                      "EXPERIENCE\nCloud Security Engineer (6 years)\nEDUCATION\nB.Tech")
    r = client.post("/api/applicants", files={"file": ("neha.pdf", resume, "application/pdf")})
    assert r.status_code == 201, r.text
    neha = r.json()
    assert neha["name"] == "Neha Gupta" and neha["years_experience"] == 6
    top = client.get(f"/api/applicants/{neha['id']}/matches", params={"limit": 3}).json()
    assert top[0]["job"]["category"] == "Cybersecurity"

    junk = make_pdf("INVOICE #9\nTotal due: Rs 400\nBill to: Acme")
    assert client.post("/api/applicants", files={"file": ("x.pdf", junk, "application/pdf")}).status_code == 422
    assert client.delete(f"/api/applicants/{neha['id']}").status_code == 204
    assert len(client.get("/api/applicants").json()) == 20


def test_demo_seed_endpoint_is_idempotent(client):
    r = client.post("/api/demo/seed").json()
    assert r == {"created": False, "companies": 60, "jobs": 200, "applicants": 20}


# ---------------------------------------------------------------- migration
def test_old_database_gets_new_columns(settings_env):
    """A v2.0 database (no company/category columns) is upgraded in place on startup."""
    from sqlalchemy import inspect, text

    from app.db import get_engine, init_db

    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(text("CREATE TABLE job (id INTEGER PRIMARY KEY, title VARCHAR(200) NOT NULL, "
                          "description VARCHAR NOT NULL, required_skills JSON, nice_to_have_skills JSON, "
                          "min_years_experience FLOAT NOT NULL, created_at DATETIME NOT NULL)"))
        conn.execute(text("INSERT INTO job VALUES (1, 'Old role', 'An old role description', '[]', '[]', 0, "
                          "'2026-01-01 00:00:00')"))
    init_db()
    cols = {c["name"] for c in inspect(engine).get_columns("job")}
    assert {"company_id", "category", "level", "location", "work_mode", "max_years_experience"} <= cols
    from app.db import Job
    with Session(engine) as s:
        assert s.get(Job, 1).title == "Old role"
