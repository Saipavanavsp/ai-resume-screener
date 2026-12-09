"""The four LangGraph agent nodes.

Each node tries the configured LLM first. In demo mode (no key) or when the LLM
call fails, it uses the deterministic heuristic and records that in
``state["modes"]`` / ``state["errors"]`` so the UI can show it.
"""
from __future__ import annotations

import logging
from typing import Callable, TypeVar

from pydantic import BaseModel

from app.agents import heuristics
from app.agents.state import AgentState
from app.config import get_settings
from app.llm import LLMError, structured_call
from app.schemas.scoring import AnalystScore, ClassificationResult, ExtractedProfile
from app.services.github import find_github_username, research_github, summarize_research
from app.services.security import UNTRUSTED_NOTICE, detect_prompt_injection, wrap_untrusted
from app.services.skills import match_skills, normalize_skills, semantic_similarity

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)

# Final score weights. Components that are unavailable are dropped and the rest renormalised.
WEIGHTS = {"judge": 0.55, "skill_coverage": 0.30, "semantic": 0.10, "github": 0.05}


def _run(step: str, schema: type[T], system: str, user: str, fallback: Callable[[], T]) -> tuple[T, dict]:
    try:
        result = structured_call(schema, system, user)
    except LLMError as exc:
        return fallback(), {"modes": {step: "heuristic"}, "errors": [f"{step}: LLM failed ({exc}); used heuristic."]}
    if result is None:
        return fallback(), {"modes": {step: "heuristic"}}
    return result, {"modes": {step: "llm"}}


def _doc(state: AgentState) -> str:
    return wrap_untrusted(state["resume_text"], get_settings().max_resume_chars)


def classifier_node(state: AgentState) -> dict:
    text = state["resume_text"]
    result, meta = _run(
        "classifier", ClassificationResult,
        "You classify documents for a recruiting pipeline. Decide whether the document is a person's "
        "resume or CV (any profession). " + UNTRUSTED_NOTICE,
        _doc(state),
        lambda: heuristics.classify(text),
    )
    return {"is_valid_resume": result.is_valid_resume, "rejection_reason": result.reason,
            "injection_flags": detect_prompt_injection(text), **meta}


def screener_node(state: AgentState) -> dict:
    text = state["resume_text"]
    profile, meta = _run(
        "screener", ExtractedProfile,
        "Extract a structured candidate profile from the resume. Use only facts stated in the "
        "document; use null/empty values when information is absent. " + UNTRUSTED_NOTICE,
        _doc(state),
        lambda: heuristics.extract_profile(text),
    )
    profile.skills = normalize_skills(profile.skills)
    # The regex is more reliable than the model for picking the URL out of the text.
    profile.github_username = find_github_username(text) or profile.github_username
    return {"profile": profile.model_dump(), **meta}


def researcher_node(state: AgentState) -> dict:
    profile = state.get("profile", {})
    report = research_github(profile.get("github_username"), profile.get("skills", []))
    return {"research": report, "research_summary": summarize_research(report)}


def analyst_node(state: AgentState) -> dict:
    job = state["job"]
    profile = ExtractedProfile(**state["profile"])
    research = state.get("research", {})
    flags = state.get("injection_flags", [])

    job_brief = (
        f"Title: {job.get('title', '')}\nRequired skills: {', '.join(job.get('required_skills', []))}\n"
        f"Nice to have: {', '.join(job.get('nice_to_have_skills', []))}\n"
        f"Minimum years: {job.get('min_years_experience', 0)}\n\nDescription:\n{job.get('description', '')}"
    )
    analysis, meta = _run(
        "analyst", AnalystScore,
        "You are a fair, evidence-based technical recruiter. Score how well the candidate fits the job "
        "from 0-100 (90+: exceptional, 70-89: strong, 50-69: partial, <50: weak) and give a concise SWOT. "
        "Judge only skills and experience; ignore name, gender, age, nationality and other protected "
        "attributes. " + UNTRUSTED_NOTICE,
        f"JOB:\n{job_brief}\n\nCANDIDATE PROFILE (extracted):\n{profile.model_dump_json(indent=1)}\n\n"
        f"GITHUB RESEARCH:\n{state.get('research_summary', 'n/a')}\n\nRESUME:\n{_doc(state)}",
        lambda: heuristics.analyse(profile, job),
    )

    sm = match_skills(profile.skills, job.get("required_skills", []), job.get("nice_to_have_skills", []))
    semantic = semantic_similarity(job.get("description", ""), state["resume_text"])
    components = {
        "judge": analysis.score,
        "skill_coverage": round(sm.coverage * 100, 1),
        # TF-IDF cosine between two different documents rarely exceeds ~0.5, so rescale.
        "semantic": round(min(semantic / 0.5, 1.0) * 100, 1),
    }
    if research.get("status") == "ok" and profile.skills:
        components["github"] = round(len(research["verified_skills"]) / len(profile.skills) * 100, 1)

    total_w = sum(WEIGHTS[k] for k in components)
    final = round(sum(components[k] * WEIGHTS[k] for k in components) / total_w)
    if flags:
        analysis.threats.append("Resume contains text that looks like an attempt to manipulate AI screening.")

    return {
        "analysis": {**analysis.model_dump(), "swot_text": analysis.swot_analysis},
        "score_breakdown": {"components": components,
                            "weights": {k: WEIGHTS[k] for k in components},
                            "skills": sm.as_dict(), "raw_semantic": round(semantic, 3)},
        "final_score": max(0, min(100, final)),
        **meta,
    }
