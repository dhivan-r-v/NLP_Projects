import asyncio
import csv
import io
from contextlib import asynccontextmanager
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.news import db
from src.news.classifier import NewsClassifier
from src.news.config import FEEDS, FETCH_INTERVAL_MIN, FRONTEND_DIR, REVIEW_THRESHOLD
from src.news.pipeline import ingest
from src.routing.store import route_article

classifier = NewsClassifier()
CATEGORIES = classifier.categories


async def _poll_feeds():
    while True:
        try:
            await asyncio.to_thread(ingest, classifier)
        except Exception as exc:  # keep the poller alive through transient failures
            print(f"[newsdesk] fetch failed: {exc}")
        await asyncio.sleep(FETCH_INTERVAL_MIN * 60)


@asynccontextmanager
async def lifespan(app):
    db.init_db()
    task = asyncio.create_task(_poll_feeds()) if FETCH_INTERVAL_MIN > 0 else None
    yield
    if task:
        task.cancel()


app = FastAPI(title="NewsDesk — News Classification", lifespan=lifespan)


# ---------- models ----------

class Article(BaseModel):
    text: str


class ClassifyRequest(BaseModel):
    title: str = Field("", max_length=500)
    text: str = Field("", max_length=20000)


class ArticleUpdate(BaseModel):
    category: Optional[str] = None
    status: Optional[Literal["new", "approved", "spiked"]] = None


# ---------- original endpoint (kept for compatibility) ----------

@app.post("/predict")
def predict(article: Article):
    category = classifier.classify([article.text])[0]["category"]
    route_article(article.text, category)
    return {"category": category}


# ---------- editor desk API ----------

@app.get("/api/meta")
def meta():
    return {
        "categories": CATEGORIES,
        "review_threshold": REVIEW_THRESHOLD,
        "fetch_interval_min": FETCH_INTERVAL_MIN,
        "feeds": [f["name"] for f in FEEDS],
        "last_fetch": db.last_fetch_run(),
    }


@app.get("/api/stats")
def stats():
    return db.stats(REVIEW_THRESHOLD)


@app.get("/api/articles")
def articles(
    status: Optional[Literal["new", "approved", "spiked"]] = None,
    category: Optional[str] = None,
    review: bool = False,
    q: Optional[str] = Query(None, max_length=200),
    limit: int = Query(1000, ge=1, le=5000),
):
    return db.list_articles(
        status=status,
        category=category,
        review_below=REVIEW_THRESHOLD if review else None,
        q=q,
        limit=limit,
    )


@app.post("/api/fetch")
async def fetch_now():
    return await asyncio.to_thread(ingest, classifier)


@app.patch("/api/articles/{article_id}")
def update(article_id: int, body: ArticleUpdate):
    art = db.get_article(article_id)
    if not art:
        raise HTTPException(404, "Article not found")
    if body.category is not None and body.category not in CATEGORIES:
        raise HTTPException(422, f"Unknown category: {body.category}")

    kwargs = {}
    if body.category is not None:
        # Re-selecting the model's own pick clears the override.
        kwargs["editor_category"] = None if body.category == art["predicted_category"] else body.category
    if body.status is not None:
        kwargs["status"] = body.status

    updated = db.update_article(article_id, **kwargs)

    # Approved stories are routed to the category's desk file (data/feeds/<category>.csv).
    if body.status == "approved" and art["status"] != "approved":
        route_article(f'{updated["title"]} — {updated["summary"]} ({updated["link"]})', updated["category"])

    return updated


@app.post("/api/classify")
def classify(body: ClassifyRequest):
    text = f"{body.title} {body.text}".strip()
    if not text:
        raise HTTPException(422, "Provide a headline or article text")
    result = classifier.classify([text])[0]
    result["needs_review"] = result["confidence"] < REVIEW_THRESHOLD
    return result


@app.get("/api/export/corrections.csv")
def export_corrections():
    """Editor overrides in the training-data shape, ready for retraining."""
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["news_headline", "news_article", "news_category", "model_predicted"])
    for r in db.corrections():
        w.writerow([r["title"], r["summary"], r["editor_category"], r["predicted_category"]])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=editor_corrections.csv"},
    )


# ---------- frontend ----------

app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/")
def index():
    return FileResponse(FRONTEND_DIR / "index.html")
