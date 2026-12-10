"""Deployment entry point: load the saved model and answer search queries."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

import pandas as pd

from semantic_search.models.artifacts import load_model_bundle
from semantic_search.models.ranking import validate_top_k

METHODS = ("semantic", "keyword")


class SearchService:
    """The object an application (CLI, web API, notebook) uses to search."""

    def __init__(self, bundle: Dict[str, Any]) -> None:
        self._engines = {"semantic": bundle["semantic"], "keyword": bundle["tfidf"]}
        self.metadata: Dict[str, Any] = bundle["metadata"]

    @classmethod
    def from_file(cls, path: str | Path) -> "SearchService":
        return cls(load_model_bundle(path))

    @property
    def document_count(self) -> int:
        return len(self._engines["semantic"].documents)

    def search(self, query: str, top_k: int = 5, method: str = "semantic") -> pd.DataFrame:
        """Return the top_k documents for the query, most relevant first."""
        if method not in METHODS:
            raise ValueError(f"method must be one of {METHODS}")
        validate_top_k(top_k)
        return self._engines[method].search(query, top_k=top_k)
