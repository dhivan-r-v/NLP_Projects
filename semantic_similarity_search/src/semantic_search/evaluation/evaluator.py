"""Model evaluation: compare the semantic engine with the TF-IDF baseline."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Collection, Dict, List, Tuple

import pandas as pd
import yaml

from semantic_search.errors import ConfigError
from semantic_search.evaluation.metrics import (
    hit_rate_at_k, ndcg_at_k, precision_at_k, reciprocal_rank)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class EvalQuery:
    query: str
    relevant_categories: Tuple[str, ...]


def load_eval_queries(path: str | Path) -> List[EvalQuery]:
    path = Path(path)
    if not path.exists():
        raise ConfigError(f"Evaluation queries file not found: {path}")
    with open(path, "r", encoding="utf-8") as file:
        raw = yaml.safe_load(file) or {}

    queries = []
    for item in raw.get("queries", []):
        if "query" not in item or not item.get("relevant_categories"):
            raise ConfigError("Each evaluation query needs 'query' and 'relevant_categories'")
        queries.append(EvalQuery(item["query"], tuple(item["relevant_categories"])))
    if not queries:
        raise ConfigError(f"No queries found in {path}")
    return queries


def evaluate_engine(engine: Any, queries: List[EvalQuery], documents: pd.DataFrame,
                    candidate_ids: Collection, k: int) -> pd.DataFrame:
    """Search only the candidate documents; relevant = same category as the query topic."""
    candidates = documents[documents["doc_id"].isin(candidate_ids)]
    rows = []
    for item in queries:
        relevant = set(candidates.loc[
            candidates["category"].isin(item.relevant_categories), "doc_id"])
        if not relevant:
            logger.warning("Skipping query with no relevant documents: %s", item.query)
            continue
        retrieved = engine.search(item.query, top_k=k, candidate_ids=candidate_ids)["doc_id"].tolist()
        rows.append({
            "query": item.query,
            f"precision@{k}": precision_at_k(retrieved, relevant, k),
            f"hit_rate@{k}": hit_rate_at_k(retrieved, relevant, k),
            "mrr": reciprocal_rank(retrieved, relevant),
            f"ndcg@{k}": ndcg_at_k(retrieved, relevant, k),
        })
    if not rows:
        raise ConfigError("None of the evaluation queries match a category in the data")
    return pd.DataFrame(rows)


def evaluate_bundle(bundle: Dict[str, Any], queries: List[EvalQuery],
                    k: int) -> Tuple[pd.DataFrame, Dict[str, pd.DataFrame]]:
    """Evaluate both engines on the held-out test documents saved in the bundle."""
    documents = bundle["semantic"].documents
    test_ids = set(bundle["test_doc_ids"])
    per_query = {
        "semantic": evaluate_engine(bundle["semantic"], queries, documents, test_ids, k),
        "tfidf": evaluate_engine(bundle["tfidf"], queries, documents, test_ids, k),
    }
    summary = pd.DataFrame({
        "FastText (semantic)": per_query["semantic"].drop(columns="query").mean(),
        "TF-IDF (keyword)": per_query["tfidf"].drop(columns="query").mean(),
    }).T.round(3)
    return summary, per_query
