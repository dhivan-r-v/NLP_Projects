from backend.core.text import clean_text, tokenize


def test_clean_text_matches_the_notebook_rules():
    assert clean_text("  Men's T-Shirt &amp; Cap™  ") == "Mens T Shirt and CapTM"
    assert clean_text("See https://example.com/a now") == "See now"
    assert clean_text("2.5 L bottle.") == "2.5 L bottle"


def test_tokenize_removes_stop_words_and_keeps_decimals():
    assert tokenize("Shoes for the Men's 2.5 kg") == ["shoes", "mens", "2.5", "kg"]
