"""In-memory product catalogue. A product's id is its row number."""

from collections import Counter
from pathlib import Path

import pandas as pd


class Catalogue:
    def __init__(self, file: Path):
        table = pd.read_csv(file, index_col="id", keep_default_na=False,
                            na_values={"price": "", "list_price": "", "rating": "", "rating_count": ""})
        table = table.reset_index()
        self._products = table.astype(object).where(table.notna(), None).to_dict("records")
        self._search_names = [product["name"].casefold() for product in self._products]
        # Most-reviewed products come first when browsing and in suggestions.
        self._popular = sorted(
            range(len(self._products)),
            key=lambda i: self._products[i]["rating_count"] or 0,
            reverse=True,
        )

    def __len__(self) -> int:
        return len(self._products)

    def __contains__(self, product_id: int) -> bool:
        return 0 <= product_id < len(self._products)

    def get(self, product_id: int) -> dict:
        return self._products[product_id]

    def departments(self) -> list[dict]:
        counts = Counter(product["department"] for product in self._products)
        return [{"name": name, "count": count} for name, count in counts.most_common()]

    def browse(self, department: str | None, offset: int, limit: int) -> tuple[list[dict], int]:
        ids = self._popular
        if department:
            ids = [i for i in ids if self._products[i]["department"] == department]
        return [self._products[i] for i in ids[offset:offset + limit]], len(ids)

    def suggest(self, text: str, limit: int) -> list[dict]:
        """Products whose name contains every typed word, or whose id was typed."""
        text = text.strip().casefold()
        words = text.split()
        if not words:
            return []

        found = []
        if text.isascii() and text.isdigit() and int(text) in self:
            found.append(int(text))
        for i in self._popular:
            if len(found) >= limit:
                break
            if i not in found and all(word in self._search_names[i] for word in words):
                found.append(i)
        return [self._products[i] for i in found[:limit]]
