import pytest

from eval.evaluate import classification_metrics, ndcg_at_k, precision_at_k, spearman


def test_classification_metrics():
    m = classification_metrics([True, True, False, False], [True, False, True, False])
    assert m["precision"] == 0.5 and m["recall"] == 0.5 and m["accuracy"] == 0.5


def test_perfect_ranking():
    grades = [3, 2, 1, 0]
    assert spearman([4, 3, 2, 1], grades) == pytest.approx(1.0)
    assert ndcg_at_k([4, 3, 2, 1], grades, 4) == pytest.approx(1.0)
    assert precision_at_k([4, 3, 2, 1], grades, 2) == 1.0


def test_reversed_ranking():
    grades = [3, 2, 1, 0]
    assert spearman([1, 2, 3, 4], grades) == pytest.approx(-1.0)
    assert ndcg_at_k([1, 2, 3, 4], grades, 4) < 0.7
