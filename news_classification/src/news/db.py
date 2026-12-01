"""SQLite store for fetched stories and the editor's decisions."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from src.news.config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS articles (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    link               TEXT UNIQUE NOT NULL,
    title              TEXT NOT NULL,
    summary            TEXT,
    source             TEXT,
    image              TEXT,
    published          TEXT,
    fetched_at         TEXT NOT NULL,
    predicted_category TEXT NOT NULL,
    confidence         REAL NOT NULL,
    scores             TEXT NOT NULL,
    editor_category    TEXT,
    status             TEXT NOT NULL DEFAULT 'new',   -- new | approved | spiked
    updated_at         TEXT
);
CREATE INDEX IF NOT EXISTS ix_articles_status ON articles(status);

CREATE TABLE IF NOT EXISTS fetch_runs (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT NOT NULL,
    fetched    INTEGER NOT NULL,
    added      INTEGER NOT NULL,
    errors     TEXT
);
"""

CATEGORY_SQL = "COALESCE(editor_category, predicted_category)"


def now():
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with connect() as conn:
        conn.executescript(SCHEMA)


def _row(r):
    d = dict(r)
    d["scores"] = json.loads(d["scores"])
    d["category"] = d["editor_category"] or d["predicted_category"]
    return d


def existing_links(links):
    if not links:
        return set()
    with connect() as conn:
        found = set()
        links = list(links)
        for i in range(0, len(links), 500):
            chunk = links[i:i + 500]
            q = f"SELECT link FROM articles WHERE link IN ({','.join('?' * len(chunk))})"
            found.update(r["link"] for r in conn.execute(q, chunk))
        return found


def insert_articles(rows):
    with connect() as conn:
        cur = conn.executemany(
            """INSERT OR IGNORE INTO articles
               (link, title, summary, source, image, published, fetched_at,
                predicted_category, confidence, scores)
               VALUES (:link, :title, :summary, :source, :image, :published, :fetched_at,
                       :predicted_category, :confidence, :scores)""",
            [{**r, "scores": json.dumps(r["scores"])} for r in rows],
        )
        return cur.rowcount


def log_fetch_run(started_at, fetched, added, errors):
    with connect() as conn:
        conn.execute(
            "INSERT INTO fetch_runs (started_at, fetched, added, errors) VALUES (?, ?, ?, ?)",
            (started_at, fetched, added, json.dumps(errors)),
        )


def last_fetch_run():
    with connect() as conn:
        r = conn.execute("SELECT * FROM fetch_runs ORDER BY id DESC LIMIT 1").fetchone()
        if not r:
            return None
        d = dict(r)
        d["errors"] = json.loads(d["errors"] or "[]")
        return d


def list_articles(status=None, category=None, review_below=None, q=None, limit=1000):
    where, args = [], []
    if status:
        where.append("status = ?")
        args.append(status)
    if category:
        where.append(f"{CATEGORY_SQL} = ?")
        args.append(category)
    if review_below is not None:
        where.append("confidence < ? AND editor_category IS NULL")
        args.append(review_below)
    if q:
        where.append("(title LIKE ? OR summary LIKE ?)")
        args += [f"%{q}%", f"%{q}%"]

    sql = "SELECT * FROM articles"
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY COALESCE(published, fetched_at) DESC LIMIT ?"
    args.append(limit)

    with connect() as conn:
        return [_row(r) for r in conn.execute(sql, args)]


def get_article(article_id):
    with connect() as conn:
        r = conn.execute("SELECT * FROM articles WHERE id = ?", (article_id,)).fetchone()
        return _row(r) if r else None


def update_article(article_id, editor_category=..., status=...):
    sets, args = ["updated_at = ?"], [now()]
    if editor_category is not ...:
        sets.append("editor_category = ?")
        args.append(editor_category)
    if status is not ...:
        sets.append("status = ?")
        args.append(status)
    args.append(article_id)
    with connect() as conn:
        conn.execute(f"UPDATE articles SET {', '.join(sets)} WHERE id = ?", args)
    return get_article(article_id)


def stats(review_below):
    with connect() as conn:
        by_cat = conn.execute(
            f"""SELECT {CATEGORY_SQL} AS category, status, COUNT(*) AS n
                FROM articles GROUP BY 1, 2"""
        ).fetchall()
        review = conn.execute(
            "SELECT COUNT(*) FROM articles WHERE status = 'new' AND confidence < ? AND editor_category IS NULL",
            (review_below,),
        ).fetchone()[0]
        corrected = conn.execute(
            "SELECT COUNT(*) FROM articles WHERE editor_category IS NOT NULL AND editor_category != predicted_category"
        ).fetchone()[0]
        reviewed = conn.execute(
            "SELECT COUNT(*) FROM articles WHERE status != 'new' OR editor_category IS NOT NULL"
        ).fetchone()[0]

    categories, status_totals = {}, {"new": 0, "approved": 0, "spiked": 0}
    for r in by_cat:
        categories.setdefault(r["category"], {"new": 0, "approved": 0, "spiked": 0})[r["status"]] = r["n"]
        status_totals[r["status"]] = status_totals.get(r["status"], 0) + r["n"]

    return {
        "categories": categories,
        "status": status_totals,
        "needs_review": review,
        "corrected": corrected,
        "reviewed": reviewed,
    }


def corrections():
    with connect() as conn:
        return [dict(r) for r in conn.execute(
            """SELECT title, summary, editor_category, predicted_category FROM articles
               WHERE editor_category IS NOT NULL AND editor_category != predicted_category"""
        )]
