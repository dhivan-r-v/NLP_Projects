"""Keyword baseline: TF-IDF + cosine similarity."""

from __future__ import annotations

from typing import Collection, Optional, Sequence

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from semantic_search.config import TfidfConfig
from semantic_search.data.preprocessing import TextPreprocessor
from semantic_search.models.ranking import build_results, empty_results, validate_top_k
from semantic_search.models.semantic_engine import DOCUMENT_COLUMNS


class TfidfSearchEngine:
    method = "keyword"

    def __init__(self, preprocessor: TextPreprocessor, config: TfidfConfig) -> None:
        self.preprocessor = preprocessor
        self.vectorizer = TfidfVectorizer(
            ngram_range=tuple(config.ngram_range),
            max_features=config.max_features,
            sublinear_tf=config.sublinear_tf,
        )
        self.documents: Optional[pd.DataFrame] = None
        self.matrix = None

    def fit(self, train_tokens: Sequence[Sequence[str]]) -> "TfidfSearchEngine":
        """Learn the vocabulary and word weights from the training documents only."""
        self.vectorizer.fit([" ".join(tokens) for tokens in train_tokens])
        return self

    def index(self, documents: pd.DataFrame,
              tokens: Optional[Sequence[Sequence[str]]] = None) -> "TfidfSearchEngine":
        if tokens is None:
            tokens = [self.preprocessor(text) for text in documents["search_text"]]
        self.documents = documents[DOCUMENT_COLUMNS].reset_index(drop=True)
        self.matrix = self.vectorizer.transform([" ".join(t) for t in tokens])
        return self

    def search(self, query: str, top_k: int = 5,
               candidate_ids: Optional[Collection] = None) -> pd.DataFrame:
        validate_top_k(top_k)
        if self.documents is None or self.matrix is None:
            raise RuntimeError("The engine has no index yet. Call index() first.")

        tokens = self.preprocessor(query)
        if not tokens:
            return empty_results()

        query_vector = self.vectorizer.transform([" ".join(tokens)])
        scores = cosine_similarity(query_vector, self.matrix)[0]
        # keyword search: a score of 0 means "no word in common", so it is not a result
        return build_results(self.documents, scores, top_k, candidate_ids, min_score=0.0)
