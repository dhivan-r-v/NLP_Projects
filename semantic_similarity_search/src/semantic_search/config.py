"""Typed configuration loaded from a YAML file.

Unknown keys are rejected, so a typo in config.yaml fails loudly instead of
being silently ignored.
"""

from __future__ import annotations

from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Type, TypeVar

import yaml

from semantic_search.errors import ConfigError

T = TypeVar("T")


@dataclass
class DataConfig:
    path: str = "data/raw/semantic_search_dataset.csv"
    id_column: str = "doc_id"
    title_column: str = "title"
    text_column: str = "text"
    category_column: str = "category"
    keywords_column: str = "keywords"
    title_boost: int = 2
    sample_rows: Optional[int] = None


@dataclass
class PreprocessingConfig:
    keep_negations: bool = True
    min_token_length: int = 2
    extra_stop_words: List[str] = field(default_factory=list)


@dataclass
class EmbeddingConfig:
    vector_size: int = 100
    window: int = 5
    min_count: int = 1
    epochs: int = 30
    min_n: int = 3
    max_n: int = 6
    bucket: int = 100_000
    workers: int = 4
    seed: int = 42


@dataclass
class TfidfConfig:
    ngram_range: Tuple[int, int] = (1, 2)
    max_features: int = 20_000
    sublinear_tf: bool = True


@dataclass
class SplitConfig:
    test_size: float = 0.2
    random_state: int = 42


@dataclass
class SearchConfig:
    default_top_k: int = 5


@dataclass
class EvaluationConfig:
    k: int = 5
    queries_file: str = "configs/eval_queries.yaml"


@dataclass
class PathsConfig:
    model_file: str = "artifacts/semantic_search_model.pkl"
    reports_dir: str = "reports"


@dataclass
class AppConfig:
    data: DataConfig = field(default_factory=DataConfig)
    preprocessing: PreprocessingConfig = field(default_factory=PreprocessingConfig)
    embedding: EmbeddingConfig = field(default_factory=EmbeddingConfig)
    tfidf: TfidfConfig = field(default_factory=TfidfConfig)
    split: SplitConfig = field(default_factory=SplitConfig)
    search: SearchConfig = field(default_factory=SearchConfig)
    evaluation: EvaluationConfig = field(default_factory=EvaluationConfig)
    paths: PathsConfig = field(default_factory=PathsConfig)
    root: Path = field(default_factory=Path.cwd)

    def resolve(self, relative_path: str) -> Path:
        """Turn a path from the config into an absolute path under the project root."""
        path = Path(relative_path)
        return path if path.is_absolute() else self.root / path

    def validate(self) -> None:
        if self.data.title_boost < 1:
            raise ConfigError("data.title_boost must be at least 1")
        if self.data.sample_rows is not None and self.data.sample_rows < 1:
            raise ConfigError("data.sample_rows must be positive or null")
        if self.embedding.vector_size < 1 or self.embedding.epochs < 1:
            raise ConfigError("embedding.vector_size and embedding.epochs must be positive")
        if not 0 < self.split.test_size < 1:
            raise ConfigError("split.test_size must be between 0 and 1")
        if self.search.default_top_k < 1 or self.evaluation.k < 1:
            raise ConfigError("search.default_top_k and evaluation.k must be at least 1")


def _build(cls: Type[T], values: Optional[Dict[str, Any]]) -> T:
    values = values or {}
    if not isinstance(values, dict):
        raise ConfigError(f"Section for {cls.__name__} must be a mapping")
    unknown = set(values) - {f.name for f in fields(cls)}
    if unknown:
        raise ConfigError(f"Unknown setting(s) for {cls.__name__}: {sorted(unknown)}")
    return cls(**values)


def load_config(path: str | Path = "configs/config.yaml") -> AppConfig:
    """Read a YAML file. The project root is the parent of the file's folder."""
    path = Path(path).resolve()
    if not path.exists():
        raise ConfigError(f"Config file not found: {path}")

    with open(path, "r", encoding="utf-8") as file:
        raw = yaml.safe_load(file) or {}

    sections = {
        "data": DataConfig,
        "preprocessing": PreprocessingConfig,
        "embedding": EmbeddingConfig,
        "tfidf": TfidfConfig,
        "split": SplitConfig,
        "search": SearchConfig,
        "evaluation": EvaluationConfig,
        "paths": PathsConfig,
    }
    unknown_sections = set(raw) - set(sections)
    if unknown_sections:
        raise ConfigError(f"Unknown config section(s): {sorted(unknown_sections)}")

    built = {name: _build(cls, raw.get(name)) for name, cls in sections.items()}
    built["tfidf"].ngram_range = tuple(built["tfidf"].ngram_range)

    config = AppConfig(**built, root=path.parent.parent)
    config.validate()
    return config
