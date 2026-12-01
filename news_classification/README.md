# NewsDesk — Multi-class News Classification

A web app for editors. It pulls live news from RSS feeds, classifies each story with the trained
TF-IDF + LinearSVC model, and routes it to one of seven desks: automobile, entertainment, politics,
science, sports, technology, world.

## Run

```
run_app.bat
```
Then open http://127.0.0.1:8002. The first run also fits the confidence calibrator (a few seconds).

## How it works

```
RSS feeds ──► fetcher ──► dedupe (by link) ──► clean (same spaCy steps as training)
          ──► TF-IDF ──► LinearSVC + sigmoid calibration ──► SQLite (data/newsdesk.db)
          ──► editor desk UI ──► approve ──► data/feeds/<category>.csv
```

- **Auto-fetch**: every 15 min in the background, plus a **Fetch now** button.
- **Needs review**: stories with model confidence below 50% get flagged for a human check.
- **Reroute**: the editor changes the desk from a dropdown. The model's original pick is kept.
- **Approve / Spike**: approved stories are written to their desk's CSV in `data/feeds/`.
- **Classify a story**: paste any headline or text to see how it would be routed.
- **Export corrections**: editor reroutes download as CSV in the training-data format, ready for retraining.

## Configuration (environment variables)

| Variable | Default | Meaning |
|---|---|---|
| `NEWSDESK_FETCH_INTERVAL_MIN` | `15` | Poll interval in minutes, `0` turns it off |
| `NEWSDESK_REVIEW_THRESHOLD` | `0.5` | Confidence below this is flagged for review |

The feed list is in `src/news/config.py`.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/articles?status=new&category=sports&review=true&q=` | List stories |
| PATCH | `/api/articles/{id}` `{"category": "...", "status": "approved"}` | Reroute, approve, spike |
| POST | `/api/fetch` | Fetch and classify now |
| POST | `/api/classify` `{"title": "...", "text": "..."}` | Classify ad-hoc text |
| GET | `/api/stats`, `/api/meta` | Counts and config |
| GET | `/api/export/corrections.csv` | Editor corrections |
| POST | `/predict` `{"text": "..."}` | Original endpoint, unchanged |

## Pipeline scripts (run from this folder)

```
python main.py                    # clean raw data → data/processed/cleaned_news.csv
python -m src.features.vectorizer # fit TF-IDF
python -m src.models.train        # train LinearSVC
python -m src.models.evaluate     # report + confusion matrix
python -m src.models.calibrate    # fit probability calibrator for the app
```
