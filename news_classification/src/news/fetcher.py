"""Pulls stories from RSS/Atom feeds using only the standard library."""
import html
import re
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone

import requests

HEADERS = {"User-Agent": "Mozilla/5.0 (NewsDesk classifier; RSS reader)"}
ATOM = "{http://www.w3.org/2005/Atom}"
MEDIA = "{http://search.yahoo.com/mrss/}"

_TAG_RE = re.compile(r"<[^>]+>")


def _strip_html(text):
    return re.sub(r"\s+", " ", html.unescape(_TAG_RE.sub(" ", text or ""))).strip()


def _iso(date_text):
    if not date_text:
        return None
    try:
        dt = parsedate_to_datetime(date_text)
    except (TypeError, ValueError):
        try:
            dt = datetime.fromisoformat(date_text.replace("Z", "+00:00"))
        except ValueError:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat()


def _image(item):
    for tag in (f"{MEDIA}thumbnail", f"{MEDIA}content", "enclosure"):
        el = item.find(tag)
        if el is not None and el.get("url") and (tag != "enclosure" or "image" in (el.get("type") or "image")):
            return el.get("url")
    return None


def parse_feed(xml_bytes, source):
    root = ET.fromstring(xml_bytes)
    stories = []

    items = root.findall("./channel/item") or root.findall(f"{ATOM}entry")
    for item in items:
        if item.tag == f"{ATOM}entry":
            link_el = item.find(f"{ATOM}link")
            title = item.findtext(f"{ATOM}title")
            summary = item.findtext(f"{ATOM}summary") or item.findtext(f"{ATOM}content")
            link = link_el.get("href") if link_el is not None else None
            published = item.findtext(f"{ATOM}updated") or item.findtext(f"{ATOM}published")
        else:
            title = item.findtext("title")
            summary = item.findtext("description")
            link = item.findtext("link") or item.findtext("guid")
            published = item.findtext("pubDate")

        title = _strip_html(title)
        link = (link or "").strip()
        if not title or not link:
            continue

        stories.append({
            "title": title,
            "summary": _strip_html(summary)[:1000],
            "link": link,
            "source": source,
            "image": _image(item),
            "published": _iso(published),
        })
    return stories


def fetch_feed(feed, timeout=12):
    try:
        resp = requests.get(feed["url"], headers=HEADERS, timeout=timeout)
        resp.raise_for_status()
        return {"feed": feed["name"], "stories": parse_feed(resp.content, feed["name"]), "error": None}
    except Exception as exc:  # one bad feed must not stop the others
        return {"feed": feed["name"], "stories": [], "error": str(exc)[:200]}


def fetch_all(feeds):
    with ThreadPoolExecutor(max_workers=8) as pool:
        return list(pool.map(fetch_feed, feeds))
