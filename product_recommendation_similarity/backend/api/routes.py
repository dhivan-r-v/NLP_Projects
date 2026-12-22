"""HTTP endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from backend.api import schemas
from backend.config import DEFAULT_RESULTS, MAX_QUERY_LENGTH, MAX_RESULTS
from backend.core.service import RecommendationService

router = APIRouter(prefix="/api")


def get_service(request: Request) -> RecommendationService:
    return request.app.state.service


Service = Annotated[RecommendationService, Depends(get_service)]
Limit = Annotated[int, Query(ge=1, le=MAX_RESULTS)]
SearchText = Annotated[str, Query(min_length=1, max_length=MAX_QUERY_LENGTH)]


def product_or_404(product_id: int, service: Service) -> dict:
    if product_id not in service.catalogue:
        raise HTTPException(404, f"There is no product with ID {product_id}.")
    return service.catalogue.get(product_id)


@router.get("/departments", response_model=list[schemas.Department])
def departments(service: Service):
    return service.catalogue.departments()


@router.get("/products", response_model=schemas.ProductPage)
def browse(service: Service, department: str | None = None,
           offset: Annotated[int, Query(ge=0)] = 0, limit: Limit = 24):
    products, total = service.catalogue.browse(department, offset, limit)
    return {"total": total, "products": products}


@router.get("/suggestions", response_model=list[schemas.Product])
def suggestions(service: Service, q: SearchText, limit: Limit = 7):
    return service.catalogue.suggest(q, limit)


@router.get("/products/{product_id}/similar", response_model=schemas.SimilarProducts)
def similar(service: Service, product: Annotated[dict, Depends(product_or_404)],
            limit: Limit = DEFAULT_RESULTS):
    return {"product": product, "results": service.similar_to_product(product["id"], limit)}


@router.get("/search", response_model=schemas.SearchResults)
def search(service: Service, q: SearchText, limit: Limit = DEFAULT_RESULTS):
    query, results = service.similar_to_text(q, limit)
    return {
        "query": q,
        "known_words": query.known_words,
        "unknown_words": query.unknown_words,
        "results": results,
    }
