"""Ranking metrics. `retrieved` is the ranked list of document ids, best first."""

from __future__ import annotations

import math
from typing import Collection, Sequence


def precision_at_k(retrieved: Sequence, relevant: Collection, k: int) -> float:
    """Share of the top k results that are relevant."""
    return sum(doc_id in relevant for doc_id in retrieved[:k]) / k


def hit_rate_at_k(retrieved: Sequence, relevant: Collection, k: int) -> float:
    """1.0 if at least one of the top k results is relevant, else 0.0."""
    return float(any(doc_id in relevant for doc_id in retrieved[:k]))


def reciprocal_rank(retrieved: Sequence, relevant: Collection) -> float:
    """1 / rank of the first relevant result (0 if none)."""
    for rank, doc_id in enumerate(retrieved, start=1):
        if doc_id in relevant:
            return 1.0 / rank
    return 0.0


def ndcg_at_k(retrieved: Sequence, relevant: Collection, k: int) -> float:
    """Ranking quality that rewards relevant results near the top (binary relevance).

    The ideal ranking depends on how many relevant documents exist, not on what
    was retrieved.
    """
    gains = [1 if doc_id in relevant else 0 for doc_id in retrieved[:k]]
    dcg = sum(gain / math.log2(position + 2) for position, gain in enumerate(gains))
    ideal = sum(1 / math.log2(position + 2) for position in range(min(k, len(relevant))))
    return dcg / ideal if ideal else 0.0
