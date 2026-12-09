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


class JobOut(BaseModel):
    id: int
    title: str
    description: str
    required_skills: list[str]
    nice_to_have_skills: list[str]
    min_years_experience: float
    created_at: datetime
    counts: dict[str, int] = Field(default_factory=dict)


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


class HealthOut(BaseModel):
    status: str
    llm_provider: str
    llm_mode: str
    model: str | None
