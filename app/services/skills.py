"""Skill normalisation and explainable matching.

A small alias taxonomy maps synonyms ("sklearn", "scikit learn") onto a
canonical skill so matching is not fooled by spelling, and related skills
(e.g. "Image Processing" ~ "Computer Vision") earn partial credit.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# canonical -> aliases (lower-case)
SKILL_ALIASES: dict[str, list[str]] = {
    "Python": ["python", "python3"],
    "Java": ["java"],
    "JavaScript": ["javascript", "js", "ecmascript"],
    "TypeScript": ["typescript", "ts"],
    "C++": ["c++", "cpp"],
    "Go": ["golang"],
    "SQL": ["sql", "mysql", "postgresql", "postgres", "sqlite"],
    "HTML": ["html", "html5"],
    "CSS": ["css", "css3", "tailwind", "sass"],
    "React": ["react", "react.js", "reactjs"],
    "Node.js": ["node.js", "nodejs", "express.js"],
    "FastAPI": ["fastapi"],
    "Django": ["django"],
    "Flask": ["flask"],
    "Docker": ["docker", "containers", "containerization"],
    "Kubernetes": ["kubernetes", "k8s"],
    "AWS": ["aws", "amazon web services", "ec2", "s3", "sagemaker"],
    "GCP": ["gcp", "google cloud", "vertex ai"],
    "Azure": ["azure"],
    "Git": ["git", "github", "gitlab"],
    "CI/CD": ["ci/cd", "github actions", "jenkins", "continuous integration"],
    "Machine Learning": ["machine learning", "ml", "predictive modeling", "predictive models"],
    "Deep Learning": ["deep learning", "neural networks", "neural network", "dl"],
    "PyTorch": ["pytorch", "torch"],
    "TensorFlow": ["tensorflow", "tf", "keras"],
    "Scikit-learn": ["scikit-learn", "sklearn", "scikit learn"],
    "Pandas": ["pandas"],
    "NumPy": ["numpy"],
    "NLP": ["nlp", "natural language processing", "text mining"],
    "Computer Vision": ["computer vision", "cv", "opencv", "image processing", "image recognition"],
    "LLMs": ["llm", "llms", "large language models", "gpt", "langchain", "langgraph", "rag"],
    "Transformers": ["transformers", "transformer models", "transformer", "bert", "hugging face", "huggingface"],
    "MLOps": ["mlops", "mlflow", "model deployment", "kubeflow"],
    "Data Analysis": ["data analysis", "data analytics", "eda", "exploratory data analysis"],
    "Statistics": ["statistics", "statistical modeling", "probability"],
    "Spark": ["spark", "pyspark", "apache spark"],
    "REST APIs": ["rest api", "rest apis", "restful"],
}

# Skills that partially satisfy a requirement (credit 0.5).
RELATED: dict[str, set[str]] = {
    "Deep Learning": {"PyTorch", "TensorFlow", "Transformers", "Computer Vision", "NLP"},
    "Machine Learning": {"Scikit-learn", "Deep Learning", "PyTorch", "TensorFlow"},
    "PyTorch": {"TensorFlow"},
    "TensorFlow": {"PyTorch"},
    "LLMs": {"Transformers", "NLP"},
    "Transformers": {"LLMs", "NLP"},
    "NLP": {"Transformers", "LLMs"},
    "GCP": {"AWS", "Azure"},
    "AWS": {"GCP", "Azure"},
    "Azure": {"AWS", "GCP"},
    "Kubernetes": {"Docker"},
    "MLOps": {"Docker", "CI/CD", "Kubernetes"},
    "Django": {"Flask", "FastAPI"},
    "Flask": {"Django", "FastAPI"},
    "FastAPI": {"Flask", "Django"},
}

_ALIAS_TO_CANONICAL = {a: c for c, aliases in SKILL_ALIASES.items() for a in aliases}
_ALIAS_TO_CANONICAL.update({c.lower(): c for c in SKILL_ALIASES})
# Very short aliases are too ambiguous for free-text scanning ("ts", "cv" = curriculum
# vitae, "dl"...), so only a few safe two-letter ones are scanned.
_SAFE_SHORT = {"ml", "js"}
_SCAN_ALIASES = sorted((a for a in _ALIAS_TO_CANONICAL if len(a) > 2 or a in _SAFE_SHORT),
                       key=len, reverse=True)
_SCAN_RE = re.compile(
    r"(?<![A-Za-z0-9+#])(" + "|".join(re.escape(a) for a in _SCAN_ALIASES) + r")(?![A-Za-z0-9+#])",
    re.IGNORECASE,
)


def normalize_skill(skill: str) -> str:
    key = skill.strip().lower()
    return _ALIAS_TO_CANONICAL.get(key, skill.strip())


def normalize_skills(skills: list[str]) -> list[str]:
    seen: dict[str, None] = {}
    for s in skills:
        if s and s.strip():
            seen.setdefault(normalize_skill(s), None)
    return list(seen)


_URL_RE = re.compile(r"(https?://)?(www\.)?[\w-]+\.(com|io|org|dev|net|in)/\S*", re.I)
_EMAIL_RE = re.compile(r"\S+@\S+")


def extract_skills_from_text(text: str) -> list[str]:
    text = _EMAIL_RE.sub(" ", _URL_RE.sub(" ", text))  # "github.com/x" is not the skill "Git"
    found = {_ALIAS_TO_CANONICAL[m.group(1).lower()] for m in _SCAN_RE.finditer(text)}
    return sorted(found)


@dataclass
class SkillMatch:
    matched: list[str] = field(default_factory=list)
    partial: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    nice_matched: list[str] = field(default_factory=list)
    coverage: float = 0.0  # 0..1

    def as_dict(self) -> dict:
        return {
            "matched": self.matched, "partial": self.partial, "missing": self.missing,
            "nice_to_have_matched": self.nice_matched, "coverage": round(self.coverage, 3),
        }


def match_skills(candidate: list[str], required: list[str], nice: list[str] | None = None) -> SkillMatch:
    cand = set(normalize_skills(candidate))
    req = normalize_skills(required)
    result = SkillMatch()
    credit = 0.0
    for skill in req:
        if skill in cand:
            result.matched.append(skill)
            credit += 1
        elif RELATED.get(skill, set()) & cand:
            result.partial.append(skill)
            credit += 0.5
        else:
            result.missing.append(skill)
    result.nice_matched = [s for s in normalize_skills(nice or []) if s in cand]
    result.coverage = credit / len(req) if req else 1.0
    return result


def semantic_similarity(job_text: str, resume_text: str) -> float:
    """TF-IDF cosine similarity with skill canonicalisation applied to both texts."""

    def canon(t: str) -> str:
        return t + " " + " ".join(s.replace(" ", "_") for s in extract_skills_from_text(t))

    try:
        m = TfidfVectorizer(stop_words="english", ngram_range=(1, 2)).fit_transform(
            [canon(job_text), canon(resume_text)]
        )
        return float(cosine_similarity(m[0:1], m[1:2])[0, 0])
    except ValueError:  # empty vocabulary
        return 0.0
