"""Data preparation and text preprocessing.

The same TextPreprocessor cleans documents and queries, so both are always
treated identically.
"""

from __future__ import annotations

import re
from typing import Iterable, List

import pandas as pd
from gensim.utils import simple_preprocess
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

from semantic_search.config import PreprocessingConfig

NEGATION_WORDS = frozenset({"no", "not", "nor", "never", "neither", "without", "cannot"})
_HTML_TAGS = re.compile(r"<[^>]+>")
_URLS = re.compile(r"http\S+|www\S+")


class TextPreprocessor:
    """lowercase -> remove HTML and URLs -> tokenize -> remove stop words."""

    def __init__(self, keep_negations: bool = True, min_token_length: int = 2,
                 extra_stop_words: Iterable[str] = ()) -> None:
        stop_words = set(ENGLISH_STOP_WORDS) | {w.lower() for w in extra_stop_words}
        if keep_negations:
            stop_words -= NEGATION_WORDS
        self.stop_words = frozenset(stop_words)
        self.min_token_length = min_token_length

    @classmethod
    def from_config(cls, config: PreprocessingConfig) -> "TextPreprocessor":
        return cls(config.keep_negations, config.min_token_length, config.extra_stop_words)

    def tokenize(self, text: object) -> List[str]:
        text = str(text).lower()
        text = _HTML_TAGS.sub(" ", text)
        text = _URLS.sub(" ", text)
        tokens = simple_preprocess(text, deacc=True, min_len=self.min_token_length, max_len=40)
        return [token for token in tokens if token not in self.stop_words]

    __call__ = tokenize


def build_search_text(data: pd.DataFrame, title_boost: int = 2) -> pd.Series:
    """Searchable text = title (repeated title_boost times) + text + keywords."""
    boosted_title = data["title"].map(lambda title: " ".join([title] * title_boost))
    return (boosted_title + " " + data["text"] + " " + data["keywords"]).str.strip()


def add_tokens(data: pd.DataFrame, preprocessor: TextPreprocessor,
               title_boost: int = 2) -> pd.DataFrame:
    """Add the columns search_text and tokens; drop documents with no usable word."""
    data = data.copy()
    data["search_text"] = build_search_text(data, title_boost)
    data["tokens"] = data["search_text"].map(preprocessor)
    return data[data["tokens"].str.len() > 0].reset_index(drop=True)
