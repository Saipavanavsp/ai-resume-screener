import io
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Tests always run offline and deterministic.
os.environ["LLM_PROVIDER"] = "demo"
os.environ["ENABLE_GITHUB_RESEARCH"] = "false"
os.environ.pop("NOTION_API_KEY", None)

from app.config import get_settings  # noqa: E402

RESUME_TEXT = """Priya Sharma
priya.sharma@example.com | +91 98765 43210 | github.com/priyasharma
SUMMARY
Machine learning engineer with 5 years of experience.
SKILLS
Python, PyTorch, Docker, AWS, Kubernetes
EXPERIENCE
ML Engineer - Acme (5 years)
- Trained deep learning models and deployed them with Docker
EDUCATION
B.Tech, NIT Warangal"""

JOB = {
    "title": "ML Engineer",
    "description": "Machine Learning Engineer. Required: Python, PyTorch, Deep Learning, Docker. "
                   "3+ years experience. Nice to have: AWS, MLOps.",
    "required_skills": ["Python", "PyTorch", "Deep Learning", "Docker"],
    "nice_to_have_skills": ["AWS", "MLOps"],
    "min_years_experience": 3,
}


def make_pdf(text: str) -> bytes:
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    y = 800
    for line in text.splitlines():
        c.drawString(40, y, line)
        y -= 14
    c.save()
    return buf.getvalue()


@pytest.fixture
def resume_pdf() -> bytes:
    return make_pdf(RESUME_TEXT)


@pytest.fixture
def settings_env(tmp_path, monkeypatch):
    """Isolated database + upload dir per test."""
    from app import db

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
    get_settings.cache_clear()
    db.reset_engine()
    yield
    db.reset_engine()
    get_settings.cache_clear()
