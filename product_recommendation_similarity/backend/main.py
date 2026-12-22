"""Application entry point: uvicorn backend.main:app"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from backend import config
from backend.api.routes import router
from backend.core.catalogue import Catalogue
from backend.core.recommender import Word2VecRecommender
from backend.core.service import RecommendationService


def load_service() -> RecommendationService:
    if not config.CATALOGUE_FILE.exists():
        raise FileNotFoundError(
            f"{config.CATALOGUE_FILE} is missing. Run: python -m scripts.prepare_catalogue"
        )
    return RecommendationService(
        Catalogue(config.CATALOGUE_FILE),
        Word2VecRecommender(config.WORD2VEC_MODEL, config.WORD2VEC_VECTORS, config.WORD_WEIGHTS),
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.service = load_service()  # loaded once, shared by every request
    yield


app = FastAPI(title="Product similarity", lifespan=lifespan)
app.include_router(router)
app.mount("/", StaticFiles(directory=config.FRONTEND_DIR, html=True), name="frontend")
