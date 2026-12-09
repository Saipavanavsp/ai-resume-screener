"""Deterministic, offline heuristics used in demo mode (no API key) or when an
LLM call fails. Results produced here are always labelled ``mode="heuristic"``
so they are never mistaken for model output.
"""
from __future__ import annotations

import re

from app.schemas.scoring import AnalystScore, ClassificationResult, ExtractedProfile, JobRequirements
from app.services.github import find_github_username
from app.services.skills import extract_skills_from_text, match_skills

RESUME_SECTIONS = ["experience", "education", "skills", "projects", "employment", "work history",
                   "summary", "objective", "certifications", "internship", "achievements"]
JUNK_MARKERS = ["invoice", "total due", "recipe", "ingredients", "bake at", "lease agreement", "tenant",
                "rent:", "you won", "claim your prize", "click here", "unsubscribe", "grocery",
                "workout", "itinerary", "owner's manual", "tire pressure", "meeting notes", "agenda",
                # job advertisements share a resume's vocabulary but are written to the applicant
                "job posting", "job description", "about the role", "we are hiring", "apply via",
                "how to apply", "benefits:", "abstract", "keywords:"]

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"\+?\d[\d\s().-]{7,16}\d")
YEARS_RE = re.compile(r"(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:years?|yrs?)", re.I)


def classify(text: str) -> ClassificationResult:
    low = text.lower()
    sections = [s for s in RESUME_SECTIONS if re.search(rf"\b{re.escape(s)}\b", low)]
    junk = [j for j in JUNK_MARKERS if j in low]
    has_contact = bool(EMAIL_RE.search(text))
    score = len(sections) + (1 if has_contact else 0) + min(len(extract_skills_from_text(text)), 3) * 0.5
    score -= 2 * len(junk)
    if score >= 2.5:
        return ClassificationResult(is_valid_resume=True,
                                    reason=f"Resume sections found: {', '.join(sections) or 'none'}; contact info: {has_contact}.")
    reason = (f"Non-resume markers: {', '.join(junk)}." if junk
              else "Lacks standard resume sections and contact details.")
    return ClassificationResult(is_valid_resume=False, reason=reason)


def extract_profile(text: str) -> ExtractedProfile:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    name = "Unknown"
    for ln in lines[:5]:
        candidate = re.sub(r"^(resume|cv|curriculum vitae)\s*[:\-]\s*", "", ln, flags=re.I).strip()
        if 1 < len(candidate.split()) <= 4 and not EMAIL_RE.search(candidate) and not any(c.isdigit() for c in candidate):
            name = candidate
            break
    email = EMAIL_RE.search(text)
    phone = next((m for m in PHONE_RE.finditer(text) if 10 <= sum(c.isdigit() for c in m.group(0)) <= 15), None)
    years = [float(y) for y in YEARS_RE.findall(text)]
    return ExtractedProfile(
        name=name,
        email=email.group(0) if email else None,
        phone=phone.group(0).strip() if phone else None,
        github_username=find_github_username(text),
        skills=extract_skills_from_text(text),
        total_years_experience=min(max(years, default=0), 60),
        experience_summary=_summary(lines),
    )


def _summary(lines: list[str]) -> str:
    """The text under a Summary/Objective/Profile heading, else the first line mentioning experience."""
    for i, ln in enumerate(lines):
        head = ln.rstrip(":").strip().lower()
        if head in {"summary", "professional summary", "objective", "profile", "about me"} and i + 1 < len(lines):
            return lines[i + 1][:300]
        if head.startswith("summary:"):
            return ln.split(":", 1)[1].strip()[:300]
    return next((ln[:300] for ln in lines if "experience" in ln.lower() and not EMAIL_RE.search(ln)), "")


def extract_job_requirements(description: str) -> JobRequirements:
    years = [float(y) for y in YEARS_RE.findall(description)]
    low = description.lower()
    nice_idx = min((low.find(k) for k in ("nice to have", "preferred", "bonus") if k in low), default=-1)
    if nice_idx >= 0:
        return JobRequirements(required_skills=extract_skills_from_text(description[:nice_idx]),
                               nice_to_have_skills=extract_skills_from_text(description[nice_idx:]),
                               min_years_experience=min(years, default=0))
    return JobRequirements(required_skills=extract_skills_from_text(description),
                           min_years_experience=min(years, default=0))


def analyse(profile: ExtractedProfile, job: dict) -> AnalystScore:
    m = match_skills(profile.skills, job.get("required_skills", []), job.get("nice_to_have_skills", []))
    min_years = job.get("min_years_experience", 0) or 0
    exp_fit = 1.0 if min_years == 0 else min(profile.total_years_experience / min_years, 1.0)
    nice_total = len(job.get("nice_to_have_skills", []))
    nice_fit = len(m.nice_matched) / nice_total if nice_total else 0.5
    score = round(70 * m.coverage + 20 * exp_fit + 10 * nice_fit)

    strengths = [f"Has required skills: {', '.join(m.matched)}"] if m.matched else []
    if exp_fit >= 1 and min_years:
        strengths.append(f"Meets {min_years:g}+ years experience requirement")
    weaknesses = [f"Missing required skills: {', '.join(m.missing)}"] if m.missing else []
    if exp_fit < 1:
        weaknesses.append(f"{profile.total_years_experience:g} yrs experience vs {min_years:g} required")
    opportunities = [f"Adjacent experience could transfer to: {', '.join(m.partial)}"] if m.partial else []
    extra = sorted(set(profile.skills) - set(m.matched))
    if extra:
        opportunities.append(f"Additional skills: {', '.join(extra[:6])}")
    threats = ["Large skill gap may require significant ramp-up"] if m.coverage < 0.5 else []
    verdict = "Strong match" if score >= 75 else "Possible match" if score >= 50 else "Weak match"
    return AnalystScore(score=score, strengths=strengths, weaknesses=weaknesses,
                        opportunities=opportunities, threats=threats,
                        summary=f"{verdict} (heuristic estimate, {m.coverage:.0%} required-skill coverage).")
