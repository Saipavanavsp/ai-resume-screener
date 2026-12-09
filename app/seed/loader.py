"""Write the demo catalogue into the database (idempotent)."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

from sqlmodel import Session, col, select

from app.config import get_settings
from app.db import Applicant, Candidate, Company, Job
from app.seed.applicants import APPLICANTS, resume_lines
from app.seed.companies import COMPANIES
from app.seed.pdf import write_resume_pdf
from app.seed.roles import generate_roles
from app.services.skills import extract_skills_from_text, normalize_skills

logger = logging.getLogger(__name__)


@dataclass
class SeedResult:
    created: bool
    companies: int
    jobs: int
    applicants: int


def _counts(session: Session) -> SeedResult:
    n = lambda model: len(session.exec(select(model.id)).all())  # noqa: E731
    return SeedResult(False, n(Company), len(session.exec(select(Job.id).where(col(Job.company_id).is_not(None))).all()),
                      len(session.exec(select(Applicant.id).where(Applicant.source == "seed")).all()))


def clear_demo_data(session: Session) -> None:
    """Remove seeded companies, their roles (and screenings of them) and seeded applicants."""
    jobs = session.exec(select(Job).where(col(Job.company_id).is_not(None))).all()
    job_ids = [j.id for j in jobs]
    seeded = session.exec(select(Applicant).where(Applicant.source == "seed")).all()
    applicant_ids = [a.id for a in seeded]
    for cand in session.exec(select(Candidate).where(
            col(Candidate.job_id).in_(job_ids) | col(Candidate.applicant_id).in_(applicant_ids))).all():
        Path(cand.stored_path).unlink(missing_ok=True)
        session.delete(cand)
    for a in seeded:
        if a.stored_path:
            Path(a.stored_path).unlink(missing_ok=True)
        session.delete(a)
    for j in jobs:
        session.delete(j)
    for c in session.exec(select(Company)).all():
        session.delete(c)
    session.commit()


def seed_demo_data(session: Session, reset: bool = False) -> SeedResult:
    if reset:
        clear_demo_data(session)
    existing = _counts(session)
    if existing.companies or existing.applicants:
        return existing

    companies = {}
    for spec in COMPANIES:
        company = Company(name=spec.name, industry=spec.industry, headquarters=spec.headquarters,
                          employees=spec.employees, description=f"{spec.name} {spec.blurb}.")
        session.add(company)
        companies[spec.name] = company
    session.flush()

    roles = generate_roles()
    for r in roles:
        session.add(Job(
            title=r.title, description=r.description, required_skills=r.required_skills,
            nice_to_have_skills=r.nice_to_have_skills, min_years_experience=r.min_years,
            max_years_experience=r.max_years, company_id=companies[r.company.name].id,
            category=r.family.category, level=r.level, location=r.location, work_mode=r.work_mode,
        ))

    out_dir = get_settings().applicant_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    for p in APPLICANTS:
        lines = resume_lines(p)
        text = "\n".join(line.lstrip("#- ").strip() for line in lines)
        path = out_dir / f"seed_{p.file_name}"
        write_resume_pdf(path, lines)
        skills = normalize_skills(list(p.skills) + extract_skills_from_text(text))
        session.add(Applicant(
            name=p.name, email=p.email, phone=lines[2].split(" | ")[1], headline=p.headline, location=p.location,
            years_experience=p.years, skills=skills, resume_text=text, file_name=p.file_name,
            stored_path=str(path), source="seed",
            profile={"summary": p.summary, "education": list(p.education),
                     "experience": [{"title": e.title, "company": e.company, "period": e.period}
                                    for e in p.experience],
                     "certifications": list(p.certifications), "expected_categories": list(p.expect)},
        ))
    session.commit()
    logger.info("Seeded %d companies, %d roles, %d applicants", len(COMPANIES), len(roles), len(APPLICANTS))
    return SeedResult(True, len(COMPANIES), len(roles), len(APPLICANTS))
