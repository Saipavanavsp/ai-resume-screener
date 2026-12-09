"""Helpers shared by the API routers."""
from __future__ import annotations

import logging
from collections import Counter, defaultdict
from pathlib import Path

from fastapi import HTTPException
from sqlmodel import Session, col, select

from app.db import Applicant, Candidate, CandidateStatus, Company, Job
from app.schemas.api import CompanyRef, JobOut

logger = logging.getLogger("api")


def job_or_404(session: Session, job_id: int) -> Job:
    job = session.get(Job, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return job


def applicant_or_404(session: Session, applicant_id: int) -> Applicant:
    a = session.get(Applicant, applicant_id)
    if not a:
        raise HTTPException(404, "Applicant not found")
    return a


def job_outs(session: Session, jobs: list[Job]) -> list[JobOut]:
    """Serialise jobs with company and per-status candidate counts in two queries total."""
    ids = [j.id for j in jobs]
    counts: dict[int, Counter] = defaultdict(Counter)
    if ids:
        for job_id, status in session.exec(
                select(Candidate.job_id, Candidate.status).where(col(Candidate.job_id).in_(ids))).all():
            counts[job_id][status] += 1
    company_ids = {j.company_id for j in jobs if j.company_id}
    companies = {c.id: c for c in session.exec(select(Company).where(col(Company.id).in_(company_ids))).all()} \
        if company_ids else {}
    out = []
    for j in jobs:
        c = companies.get(j.company_id)
        out.append(JobOut(
            **j.model_dump(),
            company=CompanyRef(id=c.id, name=c.name, industry=c.industry, headquarters=c.headquarters) if c else None,
            counts={s.value: counts[j.id].get(s, 0) for s in CandidateStatus},
        ))
    return out


def job_out(session: Session, job: Job) -> JobOut:
    return job_outs(session, [job])[0]


def remove_file(path: str | None) -> None:
    if not path:
        return
    try:
        Path(path).unlink(missing_ok=True)
    except OSError as exc:
        logger.warning("Could not delete %s: %s", path, exc)
