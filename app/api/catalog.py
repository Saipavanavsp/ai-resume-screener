"""Job board, companies, talent pool and two-sided matching."""
from __future__ import annotations

import shutil
from collections import Counter, defaultdict
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from sqlmodel import Session, col, select

from app import pipeline
from app.agents.nodes import classifier_node, screener_node
from app.api.common import applicant_or_404, job_or_404, job_outs, remove_file
from app.config import get_settings
from app.db import Applicant, Candidate, CandidateStatus, Company, Job, get_session
from app.schemas.api import (ApplicantDetail, ApplicantRef, ApplicantSummary, CandidateSummary, CompanyOut,
                             JobMatch, SeedOut, TalentMatch)
from app.seed.loader import seed_demo_data
from app.seed.pdf import write_resume_pdf
from app.services.matching import job_like, person_like, rank_jobs_for_people, rank_people_for_job
from app.services.pdf import PDFParseError, extract_text_from_pdf
from app.services.security import UploadRejected, safe_display_name, storage_name, validate_pdf_upload
from app.services.skills import extract_skills_from_text, normalize_skills

router = APIRouter(prefix="/api")


# ---------------------------------------------------------------- companies
@router.get("/companies", response_model=list[CompanyOut], tags=["companies"])
def list_companies(session: Session = Depends(get_session)):
    roles: dict[int, list[Job]] = defaultdict(list)
    for j in session.exec(select(Job).where(col(Job.company_id).is_not(None))).all():
        roles[j.company_id].append(j)
    out = []
    for c in session.exec(select(Company).order_by(Company.name)).all():
        cats = Counter(j.category for j in roles[c.id] if j.category)
        out.append(CompanyOut(**c.model_dump(), open_roles=len(roles[c.id]),
                              categories=[k for k, _ in cats.most_common()]))
    return out


@router.get("/companies/{company_id}", response_model=CompanyOut, tags=["companies"])
def get_company(company_id: int, session: Session = Depends(get_session)):
    c = session.get(Company, company_id)
    if not c:
        raise HTTPException(404, "Company not found")
    jobs = session.exec(select(Job).where(Job.company_id == company_id)).all()
    cats = Counter(j.category for j in jobs if j.category)
    return CompanyOut(**c.model_dump(), open_roles=len(jobs), categories=[k for k, _ in cats.most_common()])


# ---------------------------------------------------------------- applicants
def _all_jobs(session: Session) -> list[Job]:
    return list(session.exec(select(Job).order_by(Job.id)).all())


def _ref(a: Applicant) -> ApplicantRef:
    return ApplicantRef(id=a.id, name=a.name, headline=a.headline, years_experience=a.years_experience,
                        location=a.location)


def _summary(a: Applicant, matches: list[JobMatch]) -> ApplicantSummary:
    return ApplicantSummary(**_ref(a).model_dump(), email=a.email, skills=a.skills, source=a.source,
                            created_at=a.created_at, top_matches=matches)


def _job_matches(session: Session, ranked: list[dict], jobs_by_id: dict[int, Job]) -> list[JobMatch]:
    outs = {o.id: o for o in job_outs(session, [jobs_by_id[r["job_id"]] for r in ranked])}
    return [JobMatch(job=outs[r["job_id"]], **{k: v for k, v in r.items() if k != "job_id"}) for r in ranked]


@router.get("/applicants", response_model=list[ApplicantSummary], tags=["applicants"])
def list_applicants(top: int = Query(3, ge=0, le=10), session: Session = Depends(get_session)):
    applicants = session.exec(select(Applicant).order_by(Applicant.id)).all()
    jobs = _all_jobs(session)
    by_id = {j.id: j for j in jobs}
    ranked = rank_jobs_for_people([person_like(a) for a in applicants], [job_like(j) for j in jobs], top) \
        if top else {}
    return [_summary(a, _job_matches(session, ranked.get(a.id, []), by_id)) for a in applicants]


@router.get("/applicants/{applicant_id}", response_model=ApplicantDetail, tags=["applicants"])
def get_applicant(applicant_id: int, session: Session = Depends(get_session)):
    a = applicant_or_404(session, applicant_id)
    return ApplicantDetail(**_summary(a, []).model_dump(), phone=a.phone, resume_text=a.resume_text,
                           file_name=a.file_name, profile=a.profile, has_pdf=True)


@router.get("/applicants/{applicant_id}/matches", response_model=list[JobMatch], tags=["applicants"])
def applicant_matches(applicant_id: int, limit: int = Query(20, ge=1, le=200),
                      category: str | None = None, session: Session = Depends(get_session)):
    """Every role in the catalogue ranked for this resume (optionally within one category)."""
    a = applicant_or_404(session, applicant_id)
    jobs = _all_jobs(session)
    ranked = rank_jobs_for_people([person_like(a)], [job_like(j) for j in jobs])[a.id]
    by_id = {j.id: j for j in jobs}
    if category:
        ranked = [r for r in ranked if by_id[r["job_id"]].category == category]
    return _job_matches(session, ranked[:limit], by_id)


def _ensure_pdf(a: Applicant) -> Path:
    """Return the applicant's PDF, regenerating it from the stored text if the file is gone."""
    path = Path(a.stored_path) if a.stored_path else None
    if path and path.is_file():
        return path
    out = get_settings().applicant_dir
    out.mkdir(parents=True, exist_ok=True)
    path = out / storage_name()
    lines = a.resume_text.splitlines()
    write_resume_pdf(path, [f"# {lines[0]}", *lines[1:]] if lines else [a.name])
    a.stored_path = str(path)
    return path


@router.get("/applicants/{applicant_id}/resume.pdf", tags=["applicants"])
def applicant_pdf(applicant_id: int, session: Session = Depends(get_session)):
    a = applicant_or_404(session, applicant_id)
    path = _ensure_pdf(a)
    session.add(a)
    session.commit()
    return FileResponse(path, media_type="application/pdf", filename=a.file_name)


def _profile_from_text(file_name: str, text: str) -> dict:
    """Run the classifier + screener agents on a resume (LLM or heuristic mode)."""
    state = {"file_name": file_name, "resume_text": text}
    verdict = classifier_node(state)
    if not verdict["is_valid_resume"]:
        raise UploadRejected(f"This doesn't look like a resume: {verdict['rejection_reason']}")
    return screener_node({**state, **verdict})["profile"]


@router.post("/applicants", response_model=ApplicantDetail, status_code=201, tags=["applicants"])
async def create_applicant(file: UploadFile = File(...), session: Session = Depends(get_session)):
    """Add a resume to the talent pool; its job matches are available immediately."""
    settings = get_settings()
    data = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    display = safe_display_name(file.filename)
    try:
        validate_pdf_upload(data, settings.max_upload_mb)
        text = extract_text_from_pdf(data)
        profile = await run_in_threadpool(_profile_from_text, display, text)
    except (UploadRejected, PDFParseError) as exc:
        raise HTTPException(422, str(exc)) from exc

    settings.applicant_dir.mkdir(parents=True, exist_ok=True)
    path = settings.applicant_dir / storage_name()
    path.write_bytes(data)
    exp = profile.get("experience") or []
    headline = exp[0]["title"] if exp and exp[0].get("title") else (profile.get("experience_summary") or "")[:120]
    a = Applicant(
        name=profile.get("name") or "Unknown", email=profile.get("email"), phone=profile.get("phone"),
        headline=headline, years_experience=profile.get("total_years_experience") or 0,
        skills=normalize_skills((profile.get("skills") or []) + extract_skills_from_text(text)),
        resume_text=text, file_name=display, stored_path=str(path), profile=profile, source="upload",
    )
    session.add(a)
    session.commit()
    session.refresh(a)
    return get_applicant(a.id, session)


@router.delete("/applicants/{applicant_id}", status_code=204, tags=["applicants"])
def delete_applicant(applicant_id: int, session: Session = Depends(get_session)):
    a = applicant_or_404(session, applicant_id)
    for cand in session.exec(select(Candidate).where(Candidate.applicant_id == applicant_id)).all():
        cand.applicant_id = None  # keep screening history, drop the link
        session.add(cand)
    remove_file(a.stored_path)
    session.delete(a)
    session.commit()


# ---------------------------------------------------------------- matching from the role side
@router.get("/jobs/{job_id}/talent", response_model=list[TalentMatch], tags=["jobs"])
def job_talent(job_id: int, limit: int = Query(5, ge=1, le=100), session: Session = Depends(get_session)):
    """Best-matching applicants from the talent pool for this role."""
    job = job_or_404(session, job_id)
    applicants = session.exec(select(Applicant)).all()
    if not applicants:
        return []
    ranked = rank_people_for_job(job_like(job), [person_like(a) for a in applicants],
                                 [job_like(j) for j in _all_jobs(session)], limit)
    by_id = {a.id: a for a in applicants}
    screened = {c.applicant_id: c for c in session.exec(
        select(Candidate).where(Candidate.job_id == job_id, col(Candidate.applicant_id).is_not(None))).all()}
    out = []
    for r in ranked:
        cand = screened.get(r["applicant_id"])
        out.append(TalentMatch(applicant=_ref(by_id[r["applicant_id"]]),
                               candidate_id=cand.id if cand else None,
                               candidate_status=cand.status if cand else None,
                               **{k: v for k, v in r.items() if k != "applicant_id"}))
    return out


@router.post("/jobs/{job_id}/applicants/{applicant_id}/screen", response_model=CandidateSummary,
             status_code=202, tags=["jobs"])
def screen_applicant(job_id: int, applicant_id: int, session: Session = Depends(get_session)):
    """Run the full multi-agent screening for one applicant against one role."""
    job_or_404(session, job_id)
    a = applicant_or_404(session, applicant_id)
    existing = session.exec(select(Candidate).where(
        Candidate.job_id == job_id, Candidate.applicant_id == applicant_id,
        Candidate.status != CandidateStatus.failed)).first()
    if existing:
        return CandidateSummary.from_db(existing)
    src = _ensure_pdf(a)
    dest = get_settings().upload_dir / storage_name()
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)  # the candidate owns its copy; deleting it never touches the applicant
    cand = Candidate(job_id=job_id, applicant_id=a.id, file_name=a.file_name, stored_path=str(dest))
    session.add_all([a, cand])
    session.commit()
    session.refresh(cand)
    pipeline.submit(cand.id)
    session.refresh(cand)
    return CandidateSummary.from_db(cand)


# ---------------------------------------------------------------- overview
LEVEL_ORDER = ["Intern", "Junior", "Mid", "Senior", "Staff", "Principal"]


@router.get("/stats", tags=["meta"])
def stats(session: Session = Depends(get_session)):
    """Counts for the overview page plus the job board's filter options."""
    jobs = session.exec(select(Job.category, Job.level, Job.work_mode)).all()
    cats = Counter(c for c, _, _ in jobs if c)
    levels = Counter(lv for _, lv, _ in jobs if lv)
    modes = Counter(m for _, _, m in jobs if m)
    return {
        "jobs": len(jobs),
        "companies": len(session.exec(select(Company.id)).all()),
        "applicants": len(session.exec(select(Applicant.id)).all()),
        "screenings": len(session.exec(select(Candidate.id)).all()),
        "categories": [{"name": k, "count": v} for k, v in sorted(cats.items())],
        "levels": [{"name": k, "count": levels[k]} for k in LEVEL_ORDER if k in levels],
        "work_modes": [{"name": k, "count": v} for k, v in sorted(modes.items())],
    }


# ---------------------------------------------------------------- demo data
@router.post("/demo/seed", response_model=SeedOut, tags=["meta"])
def seed(session: Session = Depends(get_session)):
    """Load the demo catalogue (60 companies, 200 roles, 20 applicants) if it isn't there yet."""
    r = seed_demo_data(session)
    return SeedOut(created=r.created, companies=r.companies, jobs=r.jobs, applicants=r.applicants)
