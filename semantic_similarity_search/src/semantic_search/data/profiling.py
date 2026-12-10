"""Data understanding: a quick summary of the dataset."""

from __future__ import annotations

from typing import Any, Dict

import pandas as pd


def profile_dataset(data: pd.DataFrame) -> Dict[str, Any]:
    """Summarise size, balance, missing values and document length."""
    category_counts = data["category"].value_counts()
    words = data["text"].str.split().str.len()

    return {
        "documents": int(len(data)),
        "columns": list(data.columns),
        "empty_values": {c: int((data[c].astype(str).str.strip() == "").sum()) for c in data.columns},
        "duplicate_ids": int(data["doc_id"].duplicated().sum()),
        "duplicate_texts": int(data["text"].duplicated().sum()),
        "categories": {str(k): int(v) for k, v in category_counts.items()},
        "imbalance_ratio": round(float(category_counts.max() / category_counts.min()), 3),
        "words_per_text": {
            "min": int(words.min()),
            "mean": round(float(words.mean()), 1),
            "median": float(words.median()),
            "max": int(words.max()),
        },
    }


def format_profile(profile: Dict[str, Any]) -> str:
    lines = [f"Documents: {profile['documents']:,}",
             f"Duplicate ids / texts: {profile['duplicate_ids']} / {profile['duplicate_texts']}",
             f"Imbalance ratio (largest / smallest category): {profile['imbalance_ratio']}",
             "Documents per category:"]
    lines += [f"  {name}: {count:,}" for name, count in profile["categories"].items()]
    w = profile["words_per_text"]
    lines.append(f"Words per text: min {w['min']}, mean {w['mean']}, median {w['median']}, max {w['max']}")
    return "\n".join(lines)
