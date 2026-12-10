"""Data collection: read the CSV, check it, and give the columns standard names."""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from semantic_search.config import DataConfig
from semantic_search.errors import DataValidationError

logger = logging.getLogger(__name__)

CANONICAL_COLUMNS = ["doc_id", "title", "text", "category", "keywords"]
TEXT_COLUMNS = ["title", "text", "category", "keywords"]


def load_dataset(path: str | Path, config: DataConfig, seed: int = 42) -> pd.DataFrame:
    """Return a DataFrame with the columns doc_id, title, text, category, keywords."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"Dataset not found: {path}. Put your CSV there or change data.path in the config.")

    raw = pd.read_csv(path)
    mapping = {
        config.id_column: "doc_id",
        config.title_column: "title",
        config.text_column: "text",
        config.category_column: "category",
        config.keywords_column: "keywords",
    }
    missing = [column for column in mapping if column not in raw.columns]
    if missing:
        raise DataValidationError(
            f"Missing columns in {path.name}: {missing}. Found: {list(raw.columns)}")

    data = raw[list(mapping)].rename(columns=mapping)
    for column in TEXT_COLUMNS:
        data[column] = data[column].fillna("").astype(str)

    has_content = data["title"].str.strip().ne("") | data["text"].str.strip().ne("")
    before = len(data)
    data = data[has_content].drop_duplicates(subset=["text"])
    if len(data) < before:
        logger.info("Removed %d empty or duplicate documents", before - len(data))

    if data["doc_id"].duplicated().any():
        raise DataValidationError("doc_id values must be unique")
    if data.empty:
        raise DataValidationError("The dataset has no usable documents")

    if config.sample_rows:
        data = data.sample(n=min(config.sample_rows, len(data)), random_state=seed)

    data = data.reset_index(drop=True)
    logger.info("Loaded %d documents from %s", len(data), path)
    return data
