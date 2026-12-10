import pytest
from fastapi.testclient import TestClient

from semantic_search.api.app import create_app
from semantic_search.pipelines.training import run_training


@pytest.fixture()
def client(tiny_config):
    run_training(tiny_config)
    app = create_app(tiny_config.root / "configs" / "config.yaml")
    with TestClient(app) as test_client:
        yield test_client


def test_health_and_stats(client):
    assert client.get("/api/health").json() == {"status": "ok", "model_loaded": True}
    stats = client.get("/api/stats").json()
    assert stats["documents"] == 120 and len(stats["categories"]) == 3
    assert "FastText (semantic)" in stats["metrics"]


def test_compare_search(client):
    body = client.get("/api/search", params={"q": "doctor medicine", "top_k": 4}).json()
    assert body["semantic"]["count"] == 4 and "keyword" in body
    assert [r["rank"] for r in body["semantic"]["results"]] == [1, 2, 3, 4]
    assert isinstance(body["semantic"]["results"][0]["keywords"], list)
    assert body["tokens"] == ["doctor", "medicine"]


def test_single_method_and_unseen_words(client):
    body = client.get("/api/search", params={"q": "docctor", "method": "semantic"}).json()
    assert "keyword" not in body and body["unseen"] == ["docctor"]


@pytest.mark.parametrize("params", [
    {"q": "x", "top_k": 0}, {"q": "x", "top_k": 999}, {"q": "x", "method": "magic"}, {"q": ""}, {}])
def test_bad_requests_rejected(client, params):
    assert client.get("/api/search", params=params).status_code == 422


def test_page_and_static_files(client):
    assert "Semantic Similarity Search" in client.get("/").text
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/static/style.css").status_code == 200


def test_missing_model_returns_503(tiny_config):
    app = create_app(tiny_config.root / "configs" / "config.yaml")
    with TestClient(app) as test_client:
        assert test_client.get("/api/search", params={"q": "x"}).status_code == 503
