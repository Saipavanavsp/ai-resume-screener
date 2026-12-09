"""FastAPI application: REST API + (optionally) the built React dashboard."""
from __future__ import annotations

import csv
import io
import logging
from collections import Counter
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session, col, select

from app import pipeline
from app.agents import heuristics
from app.config import ROOT_DIR, get_settings
from app.db import Candidate, CandidateStatus, Job, get_engine, get_session, init_db
from app.llm import LLMError, structured_call
from app.schemas.api import CandidateDetail, CandidateSummary, HealthOut, JobCreate, JobOut, UploadResult
from app.schemas.scoring import JobRequirements
from app.services.security import (UploadRejected, safe_display_name, storage_name,
                                   validate_pdf_upload)
from app.services.skills import normalize_skills

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("api")
MAX_FILES_PER_UPLOAD = 50


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    init_db()
    # Resume work interrupted by a restart.
    with Session(get_engine()) as s:
        stuck = s.exec(select(Candidate.id).where(
            col(Candidate.status).in_([CandidateStatus.queued, CandidateStatus.processing]))).all()
    for cid in stuck:
        pipeline.submit(cid)
    logger.info("LLM mode: %s", settings.effective_provider)
    yield


app = FastAPI(title="AI Resume Screener", version="2.0.0", lifespan=lifespan,
              description="Multi-agent (LangGraph) resume screening and ranking API.")
app.add_middleware(CORSMiddleware, allow_origins=get_settings().cors_origin_list,
                   allow_methods=["*"], allow_headers=["*"])


# ---------------------------------------------------------------- helpers
def _job_or_404(session: Session, job_id: int) -> Job:
    job = session.get(Job, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return job


def _candidate_or_404(session: Session, candidate_id: int) -> Candidate:
    cand = session.get(Candidate, candidate_id)
    if not cand:
        raise HTTPException(404, "Candidate not found")
    return cand


def _job_out(session: Session, job: Job) -> JobOut:
    counts = Counter(session.exec(select(Candidate.status).where(Candidate.job_id == job.id)).all())
    return JobOut(**job.model_dump(), counts={s.value: counts.get(s, 0) for s in CandidateStatus})


def _remove_file(path: str) -> None:
    try:
        Path(path).unlink(missing_ok=True)
    except OSError as exc:
        logger.warning("Could not delete %s: %s", path, exc)


# ---------------------------------------------------------------- routes
@app.get("/api/health", response_model=HealthOut, tags=["meta"])
def health():
    s = get_settings()
    mode = s.effective_provider
    model = {"gemini": s.gemini_model, "anthropic": s.anthropic_model, "openai": s.openai_model}.get(mode)
    return HealthOut(status="ok", llm_provider=s.llm_provider, llm_mode=mode, model=model)


@app.post("/api/jobs", response_model=JobOut, status_code=201, tags=["jobs"])
def create_job(body: JobCreate, session: Session = Depends(get_session)):
    reqs = JobRequirements(required_skills=body.required_skills or [],
                           nice_to_have_skills=body.nice_to_have_skills or [],
                           min_years_experience=body.min_years_experience or 0)
    if not body.required_skills:
        try:
            extracted = structured_call(
                JobRequirements,
                "Extract the must-have skills, nice-to-have skills and minimum years of experience "
                "from this job description. Use short canonical skill names.",
                body.description)
        except LLMError:
            extracted = None
        extracted = extracted or heuristics.extract_job_requirements(body.description)
        reqs.required_skills = extracted.required_skills
        if body.nice_to_have_skills is None:
            reqs.nice_to_have_skills = extracted.nice_to_have_skills
        if body.min_years_experience is None:
            reqs.min_years_experience = extracted.min_years_experience

    job = Job(title=body.title, description=body.description,
              required_skills=normalize_skills(reqs.required_skills),
              nice_to_have_skills=normalize_skills(reqs.nice_to_have_skills),
              min_years_experience=reqs.min_years_experience)
    session.add(job)
    session.commit()
    session.refresh(job)
    return _job_out(session, job)


@app.get("/api/jobs", response_model=list[JobOut], tags=["jobs"])
def list_jobs(session: Session = Depends(get_session)):
    jobs = session.exec(select(Job).order_by(col(Job.created_at).desc())).all()
    return [_job_out(session, j) for j in jobs]


@app.get("/api/jobs/{job_id}", response_model=JobOut, tags=["jobs"])
def get_job(job_id: int, session: Session = Depends(get_session)):
    return _job_out(session, _job_or_404(session, job_id))


@app.delete("/api/jobs/{job_id}", status_code=204, tags=["jobs"])
def delete_job(job_id: int, session: Session = Depends(get_session)):
    job = _job_or_404(session, job_id)
    for cand in session.exec(select(Candidate).where(Candidate.job_id == job_id)).all():
        _remove_file(cand.stored_path)
        session.delete(cand)
    session.delete(job)
    session.commit()


@app.post("/api/jobs/{job_id}/resumes", response_model=list[UploadResult], status_code=202, tags=["candidates"])
async def upload_resumes(job_id: int, files: list[UploadFile] = File(...),
                         session: Session = Depends(get_session)):
    _job_or_404(session, job_id)
    if len(files) > MAX_FILES_PER_UPLOAD:
        raise HTTPException(400, f"At most {MAX_FILES_PER_UPLOAD} files per upload.")
    settings = get_settings()
    results, queued = [], []
    for f in files:
        display = safe_display_name(f.filename)
        data = await f.read(settings.max_upload_mb * 1024 * 1024 + 1)
        try:
            validate_pdf_upload(data, settings.max_upload_mb)
        except UploadRejected as exc:
            results.append(UploadResult(file_name=display, accepted=False, error=str(exc)))
            continue
        path = settings.upload_dir / storage_name()
        path.write_bytes(data)
        cand = Candidate(job_id=job_id, file_name=display, stored_path=str(path))
        session.add(cand)
        session.commit()
        session.refresh(cand)
        queued.append(cand.id)
        results.append(UploadResult(file_name=display, accepted=True, candidate_id=cand.id))
    for cid in queued:
        pipeline.submit(cid)
    return results


@app.get("/api/jobs/{job_id}/candidates", response_model=list[CandidateSummary], tags=["candidates"])
def list_candidates(job_id: int, status: CandidateStatus | None = Query(default=None),
                    session: Session = Depends(get_session)):
    _job_or_404(session, job_id)
    q = select(Candidate).where(Candidate.job_id == job_id)
    if status:
        q = q.where(Candidate.status == status)
    return [CandidateSummary.from_db(c) for c in _ranked(session.exec(q).all())]


def _ranked(cands: list[Candidate]) -> list[Candidate]:
    """Scored candidates by score desc, then everything else by upload time."""
    return sorted(cands, key=lambda c: (c.final_score is None, -(c.final_score or 0), c.created_at))


@app.get("/api/jobs/{job_id}/export.csv", tags=["candidates"])
def export_csv(job_id: int, session: Session = Depends(get_session)):
    job = _job_or_404(session, job_id)
    cands = _ranked(session.exec(select(Candidate).where(
        Candidate.job_id == job_id, Candidate.status == CandidateStatus.completed)).all())
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["rank", "name", "email", "score", "matched_skills", "missing_skills", "file", "flagged"])
    for i, c in enumerate(cands, 1):
        skills = (c.result.get("score_breakdown") or {}).get("skills", {})
        w.writerow([i, c.name, c.email, c.final_score, "; ".join(skills.get("matched", [])),
                    "; ".join(skills.get("missing", [])), c.file_name, c.injection_flagged])
    filename = "".join(ch if ch.isalnum() else "_" for ch in job.title)[:50] or "job"
    return StreamingResponse(iter([buf.getvalue()]), media_type="text/csv",
                             headers={"Content-Disposition": f'attachment; filename="{filename}_ranking.csv"'})


@app.get("/api/candidates/{candidate_id}", response_model=CandidateDetail, tags=["candidates"])
def get_candidate(candidate_id: int, session: Session = Depends(get_session)):
    cand = _candidate_or_404(session, candidate_id)
    return CandidateDetail(**CandidateSummary.from_db(cand).model_dump(), result=cand.result or {})


@app.post("/api/candidates/{candidate_id}/retry", response_model=CandidateSummary, tags=["candidates"])
def retry_candidate(candidate_id: int, session: Session = Depends(get_session)):
    cand = _candidate_or_404(session, candidate_id)
    if cand.status in (CandidateStatus.queued, CandidateStatus.processing):
        raise HTTPException(409, "Candidate is already being processed.")
    cand.status, cand.error, cand.final_score, cand.result = CandidateStatus.queued, None, None, {}
    session.add(cand)
    session.commit()
    session.refresh(cand)
    pipeline.submit(cand.id)
    session.refresh(cand)
    return CandidateSummary.from_db(cand)


@app.delete("/api/candidates/{candidate_id}", status_code=204, tags=["candidates"])
def delete_candidate(candidate_id: int, session: Session = Depends(get_session)):
    cand = _candidate_or_404(session, candidate_id)
    _remove_file(cand.stored_path)
    session.delete(cand)
    session.commit()


# ---------------------------------------------------------------- frontend
_DIST = ROOT_DIR / "frontend" / "dist"
if _DIST.is_dir():
    app.mount("/assets", StaticFiles(directory=_DIST / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(404)
        return FileResponse(_DIST / "index.html")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.api.main:app", host="0.0.0.0", port=8000, reload=True)
