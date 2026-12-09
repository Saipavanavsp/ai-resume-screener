import pytest
from pydantic import ValidationError

from app.schemas.scoring import AnalystScore, ClassificationResult, ExtractedProfile


def test_classification_result():
    obj = ClassificationResult(is_valid_resume=True, reason="Contains experience sections.")
    assert obj.is_valid_resume is True


def test_extracted_profile_defaults():
    obj = ExtractedProfile(name="Alan Turing")
    assert obj.email is None and obj.skills == [] and obj.total_years_experience == 0


@pytest.mark.parametrize("bad", [-1, 101, 250])
def test_analyst_score_is_bounded(bad):
    with pytest.raises(ValidationError):
        AnalystScore(score=bad)


def test_swot_text_rendering():
    s = AnalystScore(score=80, strengths=["PyTorch"], weaknesses=[])
    assert "Strengths: PyTorch" in s.swot_analysis
    assert "Weaknesses: None identified" in s.swot_analysis
