from semantic_search.data.preprocessing import TextPreprocessor, add_tokens, build_search_text


def test_lowercase_and_stop_words_removed():
    tokens = TextPreprocessor().tokenize("The DOCTOR is in the Hospital")
    assert tokens == ["doctor", "hospital"]


def test_html_and_urls_removed():
    tokens = TextPreprocessor().tokenize("<b>Visit</b> http://x.com/page for details")
    assert "http" not in tokens and "b" not in tokens
    assert "visit" in tokens


def test_negations_kept_by_default():
    assert "not" in TextPreprocessor().tokenize("this is not good")
    assert "not" not in TextPreprocessor(keep_negations=False).tokenize("this is not good")


def test_query_made_only_of_stop_words_is_empty():
    assert TextPreprocessor().tokenize("the and of") == []


def test_title_boost_repeats_title(tiny_dataframe):
    text = build_search_text(tiny_dataframe.head(1), title_boost=3).iloc[0]
    assert text.count(tiny_dataframe.iloc[0]["title"]) == 3


def test_add_tokens_adds_columns(tiny_dataframe):
    out = add_tokens(tiny_dataframe.head(5), TextPreprocessor())
    assert {"search_text", "tokens"} <= set(out.columns)
    assert all(len(t) > 0 for t in out["tokens"])
