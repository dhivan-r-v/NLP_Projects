"""Fetch -> dedupe -> classify -> store. Used by the poller and the 'Fetch now' button."""
import threading

from src.news import db
from src.news.config import FEEDS
from src.news.fetcher import fetch_all

_lock = threading.Lock()


def ingest(classifier, feeds=FEEDS):
    # One run at a time: the poller and a button click could otherwise overlap.
    if not _lock.acquire(blocking=False):
        return {"skipped": True, "reason": "A fetch is already running"}

    try:
        started = db.now()
        results = fetch_all(feeds)

        stories, seen = [], set()
        for res in results:
            for s in res["stories"]:
                if s["link"] not in seen:
                    seen.add(s["link"])
                    stories.append(s)

        known = db.existing_links(seen)
        fresh = [s for s in stories if s["link"] not in known]

        preds = classifier.classify([f'{s["title"]} {s["summary"]}' for s in fresh])
        rows = [
            {**s, "fetched_at": started, "predicted_category": p["category"],
             "confidence": p["confidence"], "scores": p["scores"]}
            for s, p in zip(fresh, preds)
        ]
        added = db.insert_articles(rows) if rows else 0

        errors = [{"feed": r["feed"], "error": r["error"]} for r in results if r["error"]]
        db.log_fetch_run(started, len(stories), added, errors)

        return {"skipped": False, "started_at": started, "fetched": len(stories),
                "added": added, "errors": errors}
    finally:
        _lock.release()
