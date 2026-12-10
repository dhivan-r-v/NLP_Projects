import pytest

from semantic_search.data.loader import load_dataset
from semantic_search.data.preprocessing import TextPreprocessor, add_tokens
from semantic_search.models.artifacts import load_model_bundle, save_model_bundle
from semantic_search.models.embeddings import FastTextEmbedder
from semantic_search.models.ranking import RESULT_COLUMNS
from semantic_search.models.semantic_engine import SemanticSearchEngine
from semantic_search.models.tfidf_engine import TfidfSearchEngine


@pytest.fixture()
def engines(tiny_config):
    data = load_dataset(tiny_config.resolve(tiny_config.data.path), tiny_config.data)
    pre = TextPreprocessor.from_config(tiny_config.preprocessing)
    docs = add_tokens(data, pre)
    tokens = docs["tokens"].tolist()
    embedder = FastTextEmbedder(tiny_config.embedding).train(tokens)
    semantic = SemanticSearchEngine(pre, embedder).index(docs, tokens)
    tfidf = TfidfSearchEngine(pre, tiny_config.tfidf).fit(tokens).index(docs, tokens)
    return semantic, tfidf


def test_result_structure_and_order(engines):
    semantic, _ = engines
    results = semantic.search("doctor medicine", top_k=7)
    assert list(results.columns) == RESULT_COLUMNS
    assert len(results) == 7
    assert results["rank"].tolist() == list(range(1, 8))
    assert results["score"].is_monotonic_decreasing


def test_top_k_is_respected_and_capped(engines):
    semantic, _ = engines
    assert len(semantic.search("bank", top_k=3)) == 3
    assert len(semantic.search("bank", top_k=10_000)) == len(semantic.documents)


@pytest.mark.parametrize("bad", [0, -1, 2.5, "3", True])
def test_invalid_top_k(engines, bad):
    with pytest.raises(ValueError):
        engines[0].search("bank", top_k=bad)


def test_meaning_finds_right_category(engines):
    semantic, _ = engines
    assert semantic.search("doctor prescribes medicine", top_k=5)["category"].eq("health").all()
    assert semantic.search("cricket football match", top_k=5)["category"].eq("sports").all()


def test_unseen_and_misspelled_words_still_work(engines):
    semantic, _ = engines
    assert semantic.embedder.unseen_words(["docctor"]) == ["docctor"]
    results = semantic.search("docctor medicin", top_k=5)
    assert len(results) == 5 and results["category"].eq("health").mean() >= 0.6


def test_stop_word_only_query_gives_empty_results(engines):
    for engine in engines:
        assert engine.search("the and of").empty


def test_candidate_ids_restrict_results(engines):
    semantic, tfidf = engines
    allowed = set(semantic.documents["doc_id"].iloc[:15])
    for engine in (semantic, tfidf):
        assert set(engine.search("doctor", top_k=50, candidate_ids=allowed)["doc_id"]) <= allowed


def test_tfidf_returns_nothing_without_shared_words(engines):
    _, tfidf = engines
    assert tfidf.search("zzzqqq xylophone").empty


def test_tfidf_finds_exact_keywords(engines):
    _, tfidf = engines
    assert tfidf.search("cricket", top_k=3)["category"].eq("sports").all()


def test_save_and_load_roundtrip(engines, tmp_path):
    semantic, tfidf = engines
    bundle = {"semantic": semantic, "tfidf": tfidf, "test_doc_ids": [1], "metadata": {}}
    path = save_model_bundle(bundle, tmp_path / "m.pkl")
    loaded = load_model_bundle(path)
    before = semantic.search("bank interest", top_k=5)
    after = loaded["semantic"].search("bank interest", top_k=5)
    assert before["doc_id"].tolist() == after["doc_id"].tolist()
