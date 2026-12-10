"""Shared fixtures: a tiny 3-category dataset and a matching config."""

import pandas as pd
import pytest
import yaml

from semantic_search.config import load_config

TOPICS = {
    "health": ["doctor prescribes medicine for fever", "balanced diet vitamins and exercise",
               "hospital nurse treats patients", "regular checkup keeps the heart healthy"],
    "sports": ["cricket match ended with a last over win", "football team scored a late goal",
               "athletes train hard before the tournament", "the coach praised the players"],
    "finance": ["bank raised interest rates on loans", "investors buy shares in the stock market",
                "savings account earns monthly interest", "the budget reduces tax on income"],
}


@pytest.fixture(scope="session")
def tiny_dataframe():
    rows = []
    for category, sentences in TOPICS.items():
        for i in range(10):                              # 10 variations per sentence
            for j, sentence in enumerate(sentences):
                rows.append({
                    "doc_id": len(rows) + 1,
                    "title": f"{category} story {i}-{j}",
                    "text": f"{sentence} number {i}",
                    "category": category,
                    "keywords": sentence.split()[0] + " " + sentence.split()[-1],
                })
    return pd.DataFrame(rows)


@pytest.fixture()
def tiny_config(tmp_path, tiny_dataframe):
    (tmp_path / "configs").mkdir()
    (tmp_path / "data").mkdir()
    tiny_dataframe.to_csv(tmp_path / "data" / "tiny.csv", index=False)
    (tmp_path / "configs" / "eval_queries.yaml").write_text(yaml.safe_dump({"queries": [
        {"query": "doctor and medicine", "relevant_categories": ["health"]},
        {"query": "cricket and football match", "relevant_categories": ["sports"]},
        {"query": "bank interest on savings", "relevant_categories": ["finance"]},
    ]}))
    (tmp_path / "configs" / "config.yaml").write_text(yaml.safe_dump({
        "data": {"path": "data/tiny.csv"},
        "embedding": {"vector_size": 20, "epochs": 15, "bucket": 5000, "workers": 1},
        "paths": {"model_file": "artifacts/model.pkl", "reports_dir": "reports"},
        "evaluation": {"k": 3, "queries_file": "configs/eval_queries.yaml"},
    }))
    return load_config(tmp_path / "configs" / "config.yaml")
