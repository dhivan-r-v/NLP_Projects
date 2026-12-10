import pytest

from semantic_search.evaluation.metrics import (
    hit_rate_at_k, ndcg_at_k, precision_at_k, reciprocal_rank)


def test_precision():
    assert precision_at_k([1, 2, 3, 4, 5], {1, 3}, 5) == pytest.approx(0.4)


def test_hit_rate():
    assert hit_rate_at_k([9, 8, 1], {1}, 3) == 1.0
    assert hit_rate_at_k([9, 8, 7], {1}, 3) == 0.0


def test_reciprocal_rank():
    assert reciprocal_rank([9, 8, 1], {1}) == pytest.approx(1 / 3)
    assert reciprocal_rank([9, 8], {1}) == 0.0


def test_ndcg_perfect_and_zero():
    assert ndcg_at_k([1, 2, 3], {1, 2, 3, 4}, 3) == pytest.approx(1.0)
    assert ndcg_at_k([7, 8, 9], {1, 2}, 3) == 0.0


def test_ndcg_uses_number_of_relevant_documents():
    # only one relevant document exists and it is ranked first -> perfect score
    assert ndcg_at_k([1, 7, 8], {1}, 3) == pytest.approx(1.0)
    # many relevant documents exist but only one was found -> below 1
    assert ndcg_at_k([1, 7, 8], {1, 2, 3}, 3) < 1.0


def test_ndcg_no_relevant_documents():
    assert ndcg_at_k([1, 2], set(), 2) == 0.0
