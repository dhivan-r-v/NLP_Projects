"""Text cleaning and tokenising.

These must stay identical to the notebook: the model only recognises words
that were prepared in the same way as its training data.
"""

import html
import re
import unicodedata

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS


def clean_text(text: str) -> str:
    text = html.unescape(str(text))
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"https?://\S+|www\.\S+", " ", text)
    text = re.sub(r"['’‘]", "", text)
    text = text.replace("&", " and ")
    text = re.sub(r"[^A-Za-z0-9.\s]", " ", text)
    text = re.sub(r"(?<!\d)\.|\.(?!\d)", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", clean_text(text).lower())
    return [word for word in words if word not in ENGLISH_STOP_WORDS]
