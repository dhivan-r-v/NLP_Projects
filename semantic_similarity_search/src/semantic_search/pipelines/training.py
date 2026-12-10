"""The full training workflow, from raw CSV to a saved model.

business understanding (README) -> data collection -> data understanding ->
data preparation -> model building and training -> evaluation -> save as pickle
"""

from __future__ import annotations

import json
import logging
import platform
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

import gensim
import numpy as np
import pandas as pd
import sklearn
from sklearn.model_selection import train_test_split

import semantic_search
from semantic_search.config import AppConfig
from semantic_search.data.loader import load_dataset
from semantic_search.data.preprocessing import TextPreprocessor, add_tokens
from semantic_search.data.profiling import format_profile, profile_dataset
from semantic_search.evaluation.evaluator import evaluate_bundle, load_eval_queries
from semantic_search.models.artifacts import save_model_bundle
from semantic_search.models.embeddings import FastTextEmbedder
from semantic_search.models.semantic_engine import SemanticSearchEngine
from semantic_search.models.tfidf_engine import TfidfSearchEngine

logger = logging.getLogger(__name__)


def _json_default(value: Any) -> Any:
    return value.item() if hasattr(value, "item") else str(value)


def write_json(data: Dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, default=_json_default)


def split_indices(data: pd.DataFrame, test_size: float, random_state: int):
    """Stratified split, so every category appears in both parts."""
    counts = data["category"].value_counts()
    stratify = data["category"] if counts.min() >= 2 else None
    if stratify is None:
        logger.warning("A category has fewer than 2 documents; splitting without stratification")
    return train_test_split(np.arange(len(data)), test_size=test_size,
                            random_state=random_state, stratify=stratify)


def run_profile(config: AppConfig) -> Dict[str, Any]:
    """Data understanding only."""
    data = load_dataset(config.resolve(config.data.path), config.data, config.split.random_state)
    profile = profile_dataset(data)
    write_json(profile, config.resolve(config.paths.reports_dir) / "data_profile.json")
    logger.info("Data profile\n%s", format_profile(profile))
    return profile


def run_training(config: AppConfig) -> Dict[str, Any]:
    started = time.time()
    reports_dir = config.resolve(config.paths.reports_dir)

    # data collection + understanding
    data = load_dataset(config.resolve(config.data.path), config.data, config.split.random_state)
    profile = profile_dataset(data)
    write_json(profile, reports_dir / "data_profile.json")
    logger.info("Data profile\n%s", format_profile(profile))

    # data preparation
    preprocessor = TextPreprocessor.from_config(config.preprocessing)
    documents = add_tokens(data, preprocessor, config.data.title_boost)
    all_tokens = documents["tokens"].tolist()
    train_idx, test_idx = split_indices(documents, config.split.test_size, config.split.random_state)
    train_tokens = [all_tokens[i] for i in train_idx]
    test_doc_ids = documents["doc_id"].iloc[test_idx].tolist()
    logger.info("Train documents: %d | Test documents: %d", len(train_idx), len(test_idx))

    # model building and training (labels are never used here)
    logger.info("Training FastText for %d epochs ...", config.embedding.epochs)
    embedder = FastTextEmbedder(config.embedding).train(train_tokens)
    semantic = SemanticSearchEngine(preprocessor, embedder).index(documents, all_tokens)
    tfidf = TfidfSearchEngine(preprocessor, config.tfidf).fit(train_tokens).index(documents, all_tokens)

    bundle: Dict[str, Any] = {
        "semantic": semantic,
        "tfidf": tfidf,
        "test_doc_ids": test_doc_ids,
        "metadata": {
            "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "package_version": semantic_search.__version__,
            "python": platform.python_version(),
            "gensim": gensim.__version__,
            "scikit_learn": sklearn.__version__,
            "documents": len(documents),
            "train_documents": len(train_idx),
            "test_documents": len(test_idx),
            "vocabulary_size": len(embedder.wv.key_to_index),
            "vector_size": embedder.vector_size,
            "title_boost": config.data.title_boost,
            "epochs": config.embedding.epochs,
        },
    }

    # model testing and evaluation (held-out test documents only)
    summary = None
    queries_path = config.resolve(config.evaluation.queries_file)
    if queries_path.exists():
        summary, per_query = evaluate_bundle(bundle, load_eval_queries(queries_path), config.evaluation.k)
        summary.to_csv(reports_dir / "metrics.csv")
        per_query["semantic"].to_csv(reports_dir / "per_query_semantic.csv", index=False)
        per_query["tfidf"].to_csv(reports_dir / "per_query_tfidf.csv", index=False)
        logger.info("Evaluation (k=%d)\n%s", config.evaluation.k, summary.to_string())
    else:
        logger.warning("No evaluation queries file at %s; skipping evaluation", queries_path)

    # save as pickle
    model_path = save_model_bundle(bundle, config.resolve(config.paths.model_file))
    bundle["metadata"]["training_seconds"] = round(time.time() - started, 1)
    write_json(bundle["metadata"], reports_dir / "training_summary.json")

    return {"model_path": str(model_path), "metrics": summary, "metadata": bundle["metadata"]}
