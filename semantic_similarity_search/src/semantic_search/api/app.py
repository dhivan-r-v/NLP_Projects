"""Web API and web page.

GET /                 the search page
GET /api/search       ?q=...&top_k=5&method=compare|semantic|keyword
GET /api/stats        corpus size and evaluation numbers
GET /api/health       liveness check

The trained model is loaded once at start-up. Nothing is retrained.
"""

from __future__ import annotations

import csv
import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from semantic_search.config import AppConfig, load_config
from semantic_search.errors import ModelNotFoundError
from semantic_search.service import SearchService

logger = logging.getLogger(__name__)

STATIC_DIR = Path(__file__).resolve().parent.parent / "web" / "static"
MAX_TOP_K = 50
MAX_QUERY_CHARS = 300
METHODS = ("compare", "semantic", "keyword")


def _results_to_json(results: pd.DataFrame) -> List[Dict[str, Any]]:
    rows = results.to_dict(orient="records")
    for row in rows:
        row["rank"] = int(row["rank"])
        row["score"] = round(float(row["score"]), 4)
        row["doc_id"] = row["doc_id"].item() if hasattr(row["doc_id"], "item") else row["doc_id"]
        row["keywords"] = [k.strip() for k in str(row["keywords"]).split(",") if k.strip()]
    return rows


def _read_metrics(config: AppConfig) -> Optional[Dict[str, Dict[str, float]]]:
    path = config.resolve(config.paths.reports_dir) / "metrics.csv"
    if not path.exists():
        return None
    with open(path, newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    metrics: Dict[str, Dict[str, float]] = {}
    for row in rows:
        name = row.pop("") if "" in row else next(iter(row.values()))
        metrics[name] = {k: float(v) for k, v in row.items() if k and v not in (None, "")}
    return metrics


def create_app(config_path: str | Path = "configs/config.yaml") -> FastAPI:
    config = load_config(config_path)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        model_path = config.resolve(config.paths.model_file)
        try:
            app.state.service = SearchService.from_file(model_path)
            logger.info("Model loaded: %d documents", app.state.service.document_count)
        except ModelNotFoundError as error:
            logger.error("%s", error)
            app.state.service = None
        yield

    app = FastAPI(title="Semantic Similarity Search", version="1.0.0", lifespan=lifespan)
    app.state.config = config
    app.state.service = None

    def get_service(request: Request) -> SearchService:
        service = request.app.state.service
        if service is None:
            raise HTTPException(503, "Model not loaded. Run: python -m semantic_search train")
        return service

    @app.get("/api/health")
    def health(request: Request):
        return {"status": "ok", "model_loaded": request.app.state.service is not None}

    @app.get("/api/stats")
    def stats(request: Request):
        service = get_service(request)
        documents = service._engines["semantic"].documents
        return {
            "documents": service.document_count,
            "categories": sorted(documents["category"].unique().tolist()),
            "metrics": _read_metrics(config),
            "k": config.evaluation.k,
            "metadata": service.metadata,
        }

    @app.get("/api/search")
    def search(
        request: Request,
        q: str = Query(..., min_length=1, max_length=MAX_QUERY_CHARS),
        top_k: int = Query(config.search.default_top_k, ge=1, le=MAX_TOP_K),
        method: str = Query("compare"),
    ):
        service = get_service(request)
        if method not in METHODS:
            raise HTTPException(422, f"method must be one of {METHODS}")
        query = q.strip()
        if not query:
            raise HTTPException(422, "Query is empty")

        started = time.perf_counter()
        body: Dict[str, Any] = {"query": query, "top_k": top_k, "method": method}

        semantic_engine = service._engines["semantic"]
        tokens = semantic_engine.preprocessor(query)
        body["tokens"] = tokens
        body["unseen"] = semantic_engine.embedder.unseen_words(tokens)

        for name in ("semantic", "keyword"):
            if method in (name, "compare"):
                results = _results_to_json(service.search(query, top_k, name))
                body[name] = {"count": len(results), "results": results}

        body["took_ms"] = round((time.perf_counter() - started) * 1000, 1)
        return body

    @app.exception_handler(ValueError)
    async def value_error_handler(request: Request, error: ValueError):
        return JSONResponse(status_code=422, content={"detail": str(error)})

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(STATIC_DIR / "index.html")

    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    return app
