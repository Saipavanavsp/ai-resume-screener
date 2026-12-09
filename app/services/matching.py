"""Two-sided job matching: rank roles for a resume, or applicants for a role.

Deterministic and instant (no LLM call), so the whole catalogue can be ranked
on every request. The full multi-agent screening is run on demand for the
role/applicant pairs a recruiter actually cares about.

score = 100 * (0.55 * required-skill coverage
             + 0.20 * experience fit for the role's level
             + 0.10 * nice-to-have coverage
             + 0.15 * wording overlap)
        x 0.35 if no required skill matches at all
        x 0.6  for a clear level mismatch (5+ years over the range, or 3+ years under it)
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.services.skills import extract_skills_from_text, match_skills

WEIGHTS = {"skills": 0.55, "experience": 0.20, "nice_to_have": 0.10, "semantic": 0.15}
NO_SKILL_PENALTY = 0.35
LEVEL_MISMATCH_PENALTY = 0.6
LEVEL_GAP_OVER = 5   # years above the role's range
LEVEL_GAP_UNDER = 3  # years below the role's minimum
SEMANTIC_SCALE = 0.35  # cosine at/above this counts as a full wording match


@dataclass
class JobLike:
    id: int
    text: str
    required_skills: list[str]
    nice_to_have_skills: list[str]
    min_years: float
    max_years: float | None


@dataclass
class PersonLike:
    id: int
    text: str
    skills: list[str]
    years: float


def experience_fit(years: float, min_years: float, max_years: float | None) -> float:
    """1.0 inside the role's range; falls off linearly when under- or over-qualified."""
    if years < min_years:
        return max(0.0, 1 - (min_years - years) / max(min_years, 1.0))
    if max_years is not None and years > max_years:
        return max(0.0, 1 - 0.15 * (years - max_years))
    return 1.0


def level_gate(years: float, min_years: float, max_years: float | None) -> float:
    """Whole-score multiplier for a clear level mismatch: a principal is not a junior hire,
    and a fresher is not a senior hire, however well the skills line up."""
    if max_years is not None and years - max_years >= LEVEL_GAP_OVER:
        return LEVEL_MISMATCH_PENALTY
    if min_years - years >= LEVEL_GAP_UNDER:
        return LEVEL_MISMATCH_PENALTY
    return 1.0


def experience_note(years: float, min_years: float, max_years: float | None) -> str:
    rng = f"{min_years:g}+" if max_years is None else f"{min_years:g}–{max_years:g}"
    verdict = ("under the range" if years < min_years
               else "over the range" if max_years is not None and years > max_years else "in range")
    return f"{years:g} yrs vs {rng} yrs ({verdict})"



@lru_cache(maxsize=8192)
def _canon(text: str) -> str:
    """Append canonical skill tokens so synonyms share vocabulary (cached: job texts repeat)."""
    return text + " " + " ".join(s.replace(" ", "_") for s in extract_skills_from_text(text))


@lru_cache(maxsize=4)
def _job_space(job_texts: tuple[str, ...]):
    """TF-IDF space fitted on the job catalogue only, then reused for every resume.

    Because the space never depends on which resumes are being compared, a given
    (applicant, job) pair always gets the same score, whichever page asks.
    """
    vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
    try:
        matrix = vec.fit_transform([_canon(t) for t in job_texts])
    except ValueError:  # empty vocabulary
        return None, None
    return vec, matrix


def semantic_matrix(people: list[PersonLike], jobs: list[JobLike]):
    """people x jobs cosine similarities in the catalogue's TF-IDF space."""
    vec, job_m = _job_space(tuple(j.text for j in jobs)) if jobs else (None, None)
    if vec is None or not people:
        return [[0.0] * len(jobs) for _ in people]
    return cosine_similarity(vec.transform([_canon(p.text) for p in people]), job_m)


def score_pair(person: PersonLike, job: JobLike, semantic: float) -> dict:
    sm = match_skills(person.skills, job.required_skills, job.nice_to_have_skills)
    exp = experience_fit(person.years, job.min_years, job.max_years)
    nice = len(sm.nice_matched) / len(job.nice_to_have_skills) if job.nice_to_have_skills else 0.0
    sem = min(semantic / SEMANTIC_SCALE, 1.0)
    raw = (WEIGHTS["skills"] * sm.coverage + WEIGHTS["experience"] * exp
           + WEIGHTS["nice_to_have"] * nice + WEIGHTS["semantic"] * sem)
    if job.required_skills and not sm.matched and not sm.partial:
        raw *= NO_SKILL_PENALTY
    raw *= level_gate(person.years, job.min_years, job.max_years)
    return {
        "score": round(raw * 100),
        "components": {"skills": round(sm.coverage * 100), "experience": round(exp * 100),
                       "nice_to_have": round(nice * 100), "semantic": round(sem * 100)},
        "skills": sm.as_dict(),
        "experience_note": experience_note(person.years, job.min_years, job.max_years),
    }


def rank_jobs_for_people(people: list[PersonLike], jobs: list[JobLike], limit: int | None = None
                         ) -> dict[int, list[dict]]:
    """Ranked roles for each person (whole catalogue scored in one matrix product)."""
    sims = semantic_matrix(people, jobs)
    out = {}
    for row, p in zip(sims, people):
        scored = [{"job_id": j.id, **score_pair(p, j, float(s))} for j, s in zip(jobs, row)]
        scored.sort(key=lambda r: (-r["score"], -r["components"]["skills"], r["job_id"]))
        out[p.id] = scored[:limit] if limit else scored
    return out


def rank_jobs_for_person(person: PersonLike, jobs: list[JobLike], limit: int | None = None) -> list[dict]:
    return rank_jobs_for_people([person], jobs, limit)[person.id]


def rank_people_for_job(job: JobLike, people: list[PersonLike], all_jobs: list[JobLike],
                        limit: int | None = None) -> list[dict]:
    """Ranked applicants for one role; `all_jobs` defines the shared TF-IDF space."""
    idx = next(i for i, j in enumerate(all_jobs) if j.id == job.id)
    sims = semantic_matrix(people, all_jobs)
    scored = [{"applicant_id": p.id, **score_pair(p, job, float(row[idx]))} for p, row in zip(people, sims)]
    scored.sort(key=lambda r: (-r["score"], -r["components"]["skills"], r["applicant_id"]))
    return scored[:limit] if limit else scored


def job_like(job) -> JobLike:
    """Adapter from the db.Job model."""
    text = f"{job.title}\n{job.description}\n{' '.join(job.required_skills)} {' '.join(job.nice_to_have_skills)}"
    return JobLike(id=job.id, text=text, required_skills=job.required_skills,
                   nice_to_have_skills=job.nice_to_have_skills, min_years=job.min_years_experience or 0,
                   max_years=job.max_years_experience)


def person_like(applicant) -> PersonLike:
    """Adapter from the db.Applicant model."""
    return PersonLike(id=applicant.id, text=applicant.resume_text, skills=applicant.skills,
                      years=applicant.years_experience or 0)
