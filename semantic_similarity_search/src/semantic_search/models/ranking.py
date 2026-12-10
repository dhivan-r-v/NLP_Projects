"""Shared ranking helpers used by both search engines."""

from __future__ import annotations

from typing import Collection, Optional

import numpy as np
import pandas as pd

RESULT_COLUMNS = ["rank", "score", "doc_id", "title", "category", "keywords", "text"]


def validate_top_k(top_k: int) -> None:
    if not isinstance(top_k, (int, np.integer)) or isinstance(top_k, bool) or top_k < 1:
        raise ValueError("top_k must be a positive integer")


def empty_results() -> pd.DataFrame:
    return pd.DataFrame(columns=RESULT_COLUMNS)


def build_results(documents: pd.DataFrame, scores: np.ndarray, top_k: int,
                  candidate_ids: Optional[Collection] = None,
                  min_score: Optional[float] = None) -> pd.DataFrame:
    """Return the top_k best-scoring documents, best first.

    candidate_ids  : only these documents may be returned (e.g. the test split).
    min_score      : drop results whose score is not above this value.
    """
    scores = np.asarray(scores, dtype=float)
    if candidate_ids is not None:
        allowed = documents["doc_id"].isin(candidate_ids).to_numpy()
        scores = np.where(allowed, scores, -np.inf)

    order = np.argsort(-scores, kind="stable")[:top_k]
    keep = [i for i in order
            if np.isfinite(scores[i]) and (min_score is None or scores[i] > min_score)]
    order = np.asarray(keep, dtype=int)

    results = documents.iloc[order][["doc_id", "title", "category", "keywords", "text"]].copy()
    results.insert(0, "score", scores[order])
    results.insert(0, "rank", np.arange(1, len(results) + 1))
    return results[RESULT_COLUMNS].reset_index(drop=True)
