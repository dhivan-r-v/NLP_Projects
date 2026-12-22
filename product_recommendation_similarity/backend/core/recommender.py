"""Word2Vec similarity: turns text into a vector and ranks products against it."""

from dataclasses import dataclass
from pathlib import Path

import joblib
import numpy as np
from gensim.models import Word2Vec

from backend.core.text import tokenize


@dataclass(frozen=True)
class EncodedQuery:
    vector: np.ndarray | None  # None when no word is known to the model
    known_words: list[str]
    unknown_words: list[str]


class Word2VecRecommender:
    def __init__(self, model_file: Path, vectors_file: Path, weights_file: Path):
        self._words = Word2Vec.load(str(model_file)).wv
        self._idf = joblib.load(weights_file)["idf"]
        self._product_vectors = np.load(vectors_file)

    def __len__(self) -> int:
        return len(self._product_vectors)

    def encode(self, text: str) -> EncodedQuery:
        """Average the word vectors, giving rarer words more weight."""
        words = tokenize(text)
        known = [word for word in words if word in self._words]
        unknown = [word for word in words if word not in self._words]
        if not known:
            return EncodedQuery(None, [], _unique(unknown))

        weights = np.array([self._idf[word] for word in known], dtype=np.float32)
        vector = weights @ self._words[known] / weights.sum()
        vector /= np.linalg.norm(vector)
        return EncodedQuery(vector, _unique(known), _unique(unknown))

    def product_vector(self, product_id: int) -> np.ndarray:
        return self._product_vectors[product_id]

    def rank(self, vector: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Return every product id, best match first, and all scores by product id.

        All vectors have length 1, so the dot product is the cosine similarity.
        """
        scores = self._product_vectors @ vector
        return np.argsort(-scores), scores


def _unique(words: list[str]) -> list[str]:
    return list(dict.fromkeys(words))
