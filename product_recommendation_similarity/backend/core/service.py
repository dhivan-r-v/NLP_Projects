"""Combines the recommender with the catalogue."""

import numpy as np

from backend.core.catalogue import Catalogue
from backend.core.recommender import EncodedQuery, Word2VecRecommender
from backend.core.text import clean_text


class RecommendationService:
    def __init__(self, catalogue: Catalogue, recommender: Word2VecRecommender):
        if len(catalogue) != len(recommender):
            raise ValueError(
                f"The catalogue has {len(catalogue)} products but the model has "
                f"{len(recommender)}. Run: python -m scripts.prepare_catalogue"
            )
        self.catalogue = catalogue
        self._recommender = recommender

    def similar_to_product(self, product_id: int, limit: int) -> list[dict]:
        vector = self._recommender.product_vector(product_id)
        name = self.catalogue.get(product_id)["name"]
        return self._top_matches(vector, limit, skip_names={_name_key(name)})

    def similar_to_text(self, text: str, limit: int) -> tuple[EncodedQuery, list[dict]]:
        query = self._recommender.encode(text)
        if query.vector is None:
            return query, []
        return query, self._top_matches(query.vector, limit, skip_names=set())

    def _top_matches(self, vector: np.ndarray, limit: int, skip_names: set[str]) -> list[dict]:
        """Best matches, listing each product name once.

        The dataset repeats some products under several categories. Without this
        check, a product's best match would often be itself.
        """
        ranked_ids, scores = self._recommender.rank(vector)
        seen = set(skip_names)
        matches = []
        for product_id in ranked_ids:
            product = self.catalogue.get(int(product_id))
            key = _name_key(product["name"])
            if key in seen:
                continue
            seen.add(key)
            matches.append({**product, "similarity": round(float(scores[product_id]), 3)})
            if len(matches) == limit:
                break
        return matches


def _name_key(name: str) -> str:
    return clean_text(name).casefold()
