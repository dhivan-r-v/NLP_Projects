"""Save and load the trained model as a pickle file."""

from __future__ import annotations

import logging
import pickle
from pathlib import Path
from typing import Any, Dict

from semantic_search.errors import ModelNotFoundError

logger = logging.getLogger(__name__)

REQUIRED_KEYS = {"semantic", "tfidf", "test_doc_ids", "metadata"}


def save_model_bundle(bundle: Dict[str, Any], path: str | Path) -> Path:
    """Write the bundle safely: first to a temporary file, then rename it."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    with open(temporary, "wb") as file:
        pickle.dump(bundle, file, protocol=pickle.HIGHEST_PROTOCOL)
    temporary.replace(path)
    logger.info("Saved model to %s (%.1f MB)", path, path.stat().st_size / 1e6)
    return path


def load_model_bundle(path: str | Path) -> Dict[str, Any]:
    """Load a bundle. Only load pickle files that you created or trust."""
    path = Path(path)
    if not path.exists():
        raise ModelNotFoundError(f"Model file not found: {path}. Run the train command first.")
    with open(path, "rb") as file:
        bundle = pickle.load(file)
    if not isinstance(bundle, dict) or not REQUIRED_KEYS <= set(bundle):
        raise ModelNotFoundError(f"{path} is not a valid model bundle")
    return bundle
