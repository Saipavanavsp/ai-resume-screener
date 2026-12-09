"""Request/response models for the REST API."""
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.db import CandidateStatus


class JobCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    description: str = Field(min_length=20, max_length=20_000)
    required_skills: list[str] | None = Field(
        default=None, description="Leave empty to have them extracted from the description.")
    nice_to_have_skills: list[str] | None = None
    min_years_experience: float | None = Field(default=None, ge=0, le=40)


class CompanyRef(BaseModel):
    id: int
    name: str
    industry: str
    headquarters: str


class CompanyOut(CompanyRef):
    employees: int
    description: str
    open_roles: int = 0
    categories: list[str] = Field(default_factory=list)


class JobOut(BaseModel):
    id: int
    title: str
    description: str
    required_skills: list[str]
    nice_to_have_skills: list[str]
    min_years_experience: float
    max_years_experience: float | None = None
    category: str | None = None
    level: str | None = None
    location: str | None = None
    work_mode: str | None = None
    company: CompanyRef | None = None
    created_at: datetime
    counts: dict[str, int] = Field(default_factory=dict)


class MatchBreakdown(BaseModel):
    score: int
    components: dict[str, int]
    skills: dict[str, Any]
    experience_note: str


class JobMatch(MatchBreakdown):
    job: JobOut


class ApplicantRef(BaseModel):
    id: int
    name: str
    headline: str
    years_experience: float
    location: str | None


class TalentMatch(MatchBreakdown):
    applicant: ApplicantRef
    candidate_id: int | None = None  # set if already screened for this role
    candidate_status: CandidateStatus | None = None


class ApplicantSummary(ApplicantRef):
    email: str | None
    skills: list[str]
    source: str
    created_at: datetime
    top_matches: list[JobMatch] = Field(default_factory=list)


class ApplicantDetail(ApplicantSummary):
    phone: str | None
    resume_text: str
    file_name: str
    profile: dict[str, Any]
    has_pdf: bool


class CandidateSummary(BaseModel):
    id: int
    job_id: int
    file_name: str
    status: CandidateStatus
    name: str | None
    email: str | None
    final_score: int | None
    rejection_reason: str | None
    error: str | None
    injection_flagged: bool
    created_at: datetime
    completed_at: datetime | None
    skill_match: dict[str, Any] | None = None
    applicant_id: int | None = None

    @classmethod
    def from_db(cls, cand) -> "CandidateSummary":
        skills = ((cand.result or {}).get("score_breakdown") or {}).get("skills")
        return cls(**cand.model_dump(exclude={"result", "stored_path"}), skill_match=skills)


class CandidateDetail(CandidateSummary):
    result: dict[str, Any]


class UploadResult(BaseModel):
    file_name: str
    accepted: bool
    candidate_id: int | None = None
    error: str | None = None


class SeedOut(BaseModel):
    created: bool
    companies: int
    jobs: int
    applicants: int


class HealthOut(BaseModel):
    status: str
    llm_provider: str
    llm_mode: str
    model: str | None
