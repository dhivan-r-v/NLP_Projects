"""Shapes of the API responses."""

from pydantic import BaseModel


class Product(BaseModel):
    id: int
    name: str
    department: str
    category: str
    price: float | None
    list_price: float | None
    rating: float | None
    rating_count: int | None
    image: str
    link: str


class Match(Product):
    similarity: float


class Department(BaseModel):
    name: str
    count: int


class ProductPage(BaseModel):
    total: int
    products: list[Product]


class SimilarProducts(BaseModel):
    product: Product
    results: list[Match]


class SearchResults(BaseModel):
    query: str
    known_words: list[str]
    unknown_words: list[str]
    results: list[Match]
