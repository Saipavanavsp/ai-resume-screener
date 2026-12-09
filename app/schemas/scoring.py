"""Pydantic schemas the LLM agents must return (validated structured output)."""
from pydantic import BaseModel, Field


class ClassificationResult(BaseModel):
    is_valid_resume: bool = Field(
        description="True only if the document is a person's resume/CV, False for invoices, recipes, spam, etc."
    )
    reason: str = Field(description="One-sentence explanation of the decision.")


class WorkExperience(BaseModel):
    title: str = Field(description="Job title")
    company: str = Field(default="", description="Employer name")
    years: float = Field(default=0, ge=0, le=60, description="Approximate years in this role")


class ExtractedProfile(BaseModel):
    name: str = Field(description="Applicant's full name, or 'Unknown' if absent")
    email: str | None = Field(default=None, description="Applicant's email, or null if absent")
    phone: str | None = Field(default=None, description="Phone number, or null")
    github_username: str | None = Field(default=None, description="GitHub username if a github.com link is present")
    skills: list[str] = Field(default_factory=list, description="All technical skills mentioned")
    total_years_experience: float = Field(default=0, ge=0, le=60, description="Total professional years")
    experience: list[WorkExperience] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list, description="Degrees / institutions")
    experience_summary: str = Field(default="", description="2-3 sentence summary of the career")


class AnalystScore(BaseModel):
    score: int = Field(ge=0, le=100, description="0-100 fit of the candidate for this job")
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    opportunities: list[str] = Field(default_factory=list)
    threats: list[str] = Field(default_factory=list)
    summary: str = Field(default="", description="One-paragraph hiring recommendation")

    @property
    def swot_analysis(self) -> str:
        parts = [
            ("Strengths", self.strengths), ("Weaknesses", self.weaknesses),
            ("Opportunities", self.opportunities), ("Threats", self.threats),
        ]
        return "\n".join(f"{k}: {'; '.join(v) or 'None identified'}" for k, v in parts)


class JobRequirements(BaseModel):
    required_skills: list[str] = Field(default_factory=list, description="Must-have technical skills")
    nice_to_have_skills: list[str] = Field(default_factory=list)
    min_years_experience: float = Field(default=0, ge=0, le=40)
