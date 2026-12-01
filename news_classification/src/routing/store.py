import csv
import os
from datetime import datetime
from pathlib import Path

# Absolute path so routing works no matter which folder the server starts in.
FEED_DIR = str(Path(__file__).resolve().parents[2] / "data" / "feeds")
 
 
def route_article(text, category):
 
    os.makedirs(FEED_DIR, exist_ok=True)
 
    path = f"{FEED_DIR}/{category}.csv"
 
    new_file = not os.path.exists(path)
 
    with open(path, "a", newline="", encoding="utf-8") as f:
 
        writer = csv.writer(f)
 
        if new_file:
            writer.writerow(["timestamp", "category", "text"])
 
        writer.writerow([datetime.now().isoformat(), category, text])
