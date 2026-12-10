"""Meaning-based search: cosine similarity between query and document vectors."""

from __future__ import annotations

from typing import Collection, Optional, Sequence

import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity

from semantic_search.data.preprocessing import TextPreprocessor
from semantic_search.models.embeddings import FastTextEmbedder
from semantic_search.models.ranking import build_results, empty_results, validate_top_k

DOCUMENT_COLUMNS = ["doc_id", "title", "text", "category", "keywords"]


class SemanticSearchEngine:
    method = "semantic"

    def __init__(self, preprocessor: TextPreprocessor, embedder: FastTextEmbedder) -> None:
        self.preprocessor = preprocessor
        self.embedder = embedder
        self.documents: Optional[pd.DataFrame] = None
        self.doc_vectors: Optional[np.ndarray] = None

    def index(self, documents: pd.DataFrame,
              tokens: Optional[Sequence[Sequence[str]]] = None) -> "SemanticSearchEngine":
        """Encode every document once. Pass tokens to skip tokenizing again."""
        if tokens is None:
            tokens = [self.preprocessor(text) for text in documents["search_text"]]
        self.documents = documents[DOCUMENT_COLUMNS].reset_index(drop=True)
        self.doc_vectors = self.embedder.embed_many(tokens)
        return self

    def search(self, query: str, top_k: int = 5,
               candidate_ids: Optional[Collection] = None) -> pd.DataFrame:
        validate_top_k(top_k)
        if self.documents is None or self.doc_vectors is None:
            raise RuntimeError("The engine has no index yet. Call index() first.")

        tokens = self.preprocessor(query)
        if not tokens:                       # e.g. a query made only of stop words
            return empty_results()

        query_vector = self.embedder.embed(tokens).reshape(1, -1)
        scores = cosine_similarity(query_vector, self.doc_vectors)[0]
        return build_results(self.documents, scores, top_k, candidate_ids)
