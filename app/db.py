"""Database models and session handling (SQLite by default, any SQLAlchemy URL works)."""
from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Iterator

from sqlalchemy import JSON, Column
from sqlmodel import Field, Session, SQLModel, create_engine

from app.config import get_settings


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class CandidateStatus(str, Enum):
    queued = "queued"
    processing = "processing"
    completed = "completed"
    rejected = "rejected"  # not a resume
    failed = "failed"      # unreadable PDF / internal error


class Company(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(max_length=120, unique=True, index=True)
    industry: str
    headquarters: str
    employees: int = 0
    description: str = ""
    created_at: datetime = Field(default_factory=utcnow)


class Job(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    title: str = Field(max_length=200)
    description: str
    required_skills: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    nice_to_have_skills: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    min_years_experience: float = 0
    # Optional catalogue metadata (set for job-board roles; empty for ad-hoc screening roles)
    company_id: int | None = Field(default=None, foreign_key="company.id", index=True)
    category: str | None = Field(default=None, index=True)
    level: str | None = None
    max_years_experience: float | None = None
    location: str | None = None
    work_mode: str | None = None  # Onsite | Hybrid | Remote
    created_at: datetime = Field(default_factory=utcnow)

    def as_pipeline_input(self) -> dict[str, Any]:
        return {"title": self.title, "description": self.description,
                "required_skills": self.required_skills, "nice_to_have_skills": self.nice_to_have_skills,
                "min_years_experience": self.min_years_experience}


class Candidate(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    job_id: int = Field(foreign_key="job.id", index=True)
    file_name: str
    stored_path: str
    status: CandidateStatus = Field(default=CandidateStatus.queued, index=True)
    name: str | None = None
    email: str | None = None
    final_score: int | None = Field(default=None, index=True)
    rejection_reason: str | None = None
    error: str | None = None
    injection_flagged: bool = False
    applicant_id: int | None = Field(default=None, foreign_key="applicant.id", index=True)
    result: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=utcnow)
    completed_at: datetime | None = None


class Applicant(SQLModel, table=True):
    """A person in the talent pool, independent of any one role."""
    id: int | None = Field(default=None, primary_key=True)
    name: str
    email: str | None = None
    phone: str | None = None
    headline: str = ""
    location: str | None = None
    years_experience: float = 0
    skills: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    resume_text: str
    file_name: str
    stored_path: str | None = None
    profile: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    source: str = "upload"  # "seed" | "upload"
    created_at: datetime = Field(default_factory=utcnow)


_engine = None


def get_engine():
    global _engine
    if _engine is None:
        url = get_settings().database_url
        connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
        if url.startswith("sqlite:///"):
            from pathlib import Path
            Path(url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
        _engine = create_engine(url, connect_args=connect_args)
    return _engine


def reset_engine() -> None:
    """Used by tests to point at a fresh database."""
    global _engine
    _engine = None


def init_db() -> None:
    engine = get_engine()
    SQLModel.metadata.create_all(engine)
    _add_missing_columns(engine)


def _add_missing_columns(engine) -> None:
    """Tiny forward-only migration: add nullable columns introduced after a database was created.

    ``create_all`` creates missing tables but never alters existing ones, so a database from
    an older version would otherwise crash on the new Job / Candidate columns.
    """
    from sqlalchemy import inspect, text

    insp = inspect(engine)
    for table in SQLModel.metadata.sorted_tables:
        if not insp.has_table(table.name):
            continue
        existing = {c["name"] for c in insp.get_columns(table.name)}
        for col in table.columns:
            if col.name in existing:
                continue
            if not col.nullable:
                raise RuntimeError(f"Cannot auto-add NOT NULL column {table.name}.{col.name}")
            coltype = col.type.compile(dialect=engine.dialect)
            with engine.begin() as conn:
                conn.execute(text(f'ALTER TABLE "{table.name}" ADD COLUMN "{col.name}" {coltype}'))


def get_session() -> Iterator[Session]:
    with Session(get_engine()) as session:
        yield session
