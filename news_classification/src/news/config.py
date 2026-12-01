import os
from pathlib import Path

# Project root = folder that holds models/, data/, src/
ROOT = Path(__file__).resolve().parents[2]

MODEL_PATH = ROOT / "models" / "news_model.pkl"
VECTORIZER_PATH = ROOT / "models" / "tfidf_vectorizer.pkl"
CALIBRATOR_PATH = ROOT / "models" / "news_calibrator.pkl"
DB_PATH = ROOT / "data" / "newsdesk.db"
FRONTEND_DIR = ROOT / "frontend"

# How often the background poller pulls the RSS feeds (minutes). 0 = off.
FETCH_INTERVAL_MIN = float(os.getenv("NEWSDESK_FETCH_INTERVAL_MIN", "15"))

# Stories whose top-category confidence is below this go to "Needs review".
REVIEW_THRESHOLD = float(os.getenv("NEWSDESK_REVIEW_THRESHOLD", "0.5"))

# Public RSS feeds. Mixed on purpose: general feeds (top stories, national)
# make the classifier do the real routing work.
FEEDS = [
    {"name": "BBC World", "url": "https://feeds.bbci.co.uk/news/world/rss.xml"},
    {"name": "BBC Technology", "url": "https://feeds.bbci.co.uk/news/technology/rss.xml"},
    {"name": "BBC Science", "url": "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml"},
    {"name": "BBC Entertainment", "url": "https://feeds.bbci.co.uk/news/entertainment_and_arts/rss.xml"},
    {"name": "BBC Sport", "url": "https://feeds.bbci.co.uk/sport/rss.xml"},
    {"name": "The Hindu National", "url": "https://www.thehindu.com/news/national/feeder/default.rss"},
    {"name": "NDTV Top Stories", "url": "https://feeds.feedburner.com/ndtvnews-top-stories"},
    {"name": "Times of India", "url": "https://timesofindia.indiatimes.com/rssfeedstopstories.cms"},
    {"name": "Indian Express", "url": "https://indianexpress.com/feed/"},
    {"name": "Autocar", "url": "https://www.autocar.co.uk/rss"},
]
