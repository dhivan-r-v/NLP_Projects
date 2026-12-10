"""Text representation: FastText word vectors and document vectors."""

from __future__ import annotations

import logging
from typing import List, Optional, Sequence

import numpy as np
from gensim.models import FastText
from gensim.models.fasttext import FastTextKeyedVectors

from semantic_search.config import EmbeddingConfig

logger = logging.getLogger(__name__)


class FastTextEmbedder:
    """Trains FastText and turns a list of words into one vector (the average).

    FastText builds word vectors from character n-grams, so words that were not
    in the training data (typos, new words) still get a meaningful vector.
    """

    def __init__(self, config: EmbeddingConfig) -> None:
        self.config = config
        self.wv: Optional[FastTextKeyedVectors] = None

    def train(self, sentences: Sequence[List[str]]) -> "FastTextEmbedder":
        if not sentences:
            raise ValueError("Cannot train on an empty corpus")
        c = self.config
        model = FastText(
            vector_size=c.vector_size, window=c.window, min_count=c.min_count,
            sg=1, min_n=c.min_n, max_n=c.max_n, bucket=c.bucket,
            workers=c.workers, seed=c.seed,
        )
        model.build_vocab(corpus_iterable=sentences)
        logger.info("FastText vocabulary: %d words", len(model.wv))
        model.train(corpus_iterable=sentences, total_examples=len(sentences), epochs=c.epochs)
        self.wv = model.wv           # keep only the vectors: smaller file, same search results
        return self

    def _vectors(self) -> FastTextKeyedVectors:
        if self.wv is None:
            raise RuntimeError("The embedder is not trained yet")
        return self.wv

    @property
    def vector_size(self) -> int:
        return self._vectors().vector_size

    def unseen_words(self, tokens: Sequence[str]) -> List[str]:
        known = self._vectors().key_to_index
        return [token for token in tokens if token not in known]

    def embed(self, tokens: Sequence[str]) -> np.ndarray:
        """Average of the word vectors. An empty list gives a zero vector."""
        wv = self._vectors()
        if not tokens:
            return np.zeros(wv.vector_size, dtype=np.float32)
        return np.mean([wv[token] for token in tokens], axis=0).astype(np.float32)

    def embed_many(self, documents: Sequence[Sequence[str]]) -> np.ndarray:
        return np.vstack([self.embed(tokens) for tokens in documents])
