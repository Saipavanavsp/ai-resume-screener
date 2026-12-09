import operator
from typing import Annotated, Any, TypedDict


def merge_dicts(a: dict, b: dict) -> dict:
    return {**(a or {}), **(b or {})}


class AgentState(TypedDict, total=False):
    # inputs
    file_name: str
    resume_text: str
    job: dict[str, Any]  # title, description, required_skills, nice_to_have_skills, min_years_experience
    # classifier
    is_valid_resume: bool
    rejection_reason: str
    injection_flags: list[str]
    # screener
    profile: dict[str, Any]
    # researcher
    research: dict[str, Any]
    research_summary: str
    # analyst / scoring
    analysis: dict[str, Any]
    score_breakdown: dict[str, Any]
    final_score: int
    # bookkeeping (accumulated across nodes)
    modes: Annotated[dict[str, str], merge_dicts]  # step -> "llm" | "heuristic"
    errors: Annotated[list[str], operator.add]
