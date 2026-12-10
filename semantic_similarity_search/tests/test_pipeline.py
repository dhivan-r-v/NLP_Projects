import pytest

from semantic_search.cli import main
from semantic_search.config import load_config
from semantic_search.errors import ConfigError, ModelNotFoundError
from semantic_search.pipelines.training import run_training
from semantic_search.service import SearchService


def test_train_then_serve(tiny_config):
    result = run_training(tiny_config)
    assert (tiny_config.root / "artifacts" / "model.pkl").exists()
    assert (tiny_config.root / "reports" / "metrics.csv").exists()
    assert result["metrics"].loc["FastText (semantic)", "precision@3"] >= 0.6

    service = SearchService.from_file(result["model_path"])
    assert len(service.search("doctor", top_k=4)) == 4
    assert len(service.search("doctor", top_k=2, method="keyword")) == 2
    with pytest.raises(ValueError):
        service.search("doctor", method="magic")


def test_cli_end_to_end(tiny_config, capsys):
    config_path = str(tiny_config.root / "configs" / "config.yaml")
    assert main(["train", "--config", config_path]) == 0
    assert main(["evaluate", "--config", config_path]) == 0
    assert main(["search", "bank interest", "--top-k", "2", "--config", config_path]) == 0
    assert "1. [" in capsys.readouterr().out


def test_missing_model_gives_clear_error(tiny_config):
    with pytest.raises(ModelNotFoundError):
        SearchService.from_file(tiny_config.root / "artifacts" / "nope.pkl")


def test_cli_returns_error_code_for_missing_model(tiny_config):
    config_path = str(tiny_config.root / "configs" / "config.yaml")
    assert main(["search", "x", "--config", config_path]) == 1


def test_unknown_config_key_rejected(tmp_path):
    (tmp_path / "configs").mkdir()
    (tmp_path / "configs" / "config.yaml").write_text("embedding:\n  vector_sise: 5\n")
    with pytest.raises(ConfigError):
        load_config(tmp_path / "configs" / "config.yaml")
