import hashlib
import os
from datetime import datetime, timezone

import feedparser
from dotenv import load_dotenv

load_dotenv()

SOURCE = "proz"


def _job_id(title: str, url: str) -> str:
    key = f"{title}|{url}|{SOURCE}"
    return hashlib.sha256(key.encode()).hexdigest()[:16]


def _map(entry: feedparser.FeedParserDict) -> dict:
    title = entry.get("title", "").strip()

    published = entry.get("published")
    posted_at = None
    if published:
        try:
            from email.utils import parsedate_to_datetime
            posted_at = parsedate_to_datetime(published).astimezone(timezone.utc).isoformat()
        except Exception:
            pass

    return {
        "id":          _job_id(title, entry.get("link", "")),
        "title":       title,
        "company":     None,
        "source":      SOURCE,
        "url":         entry.get("link", ""),
        "pay_text":    None,
        "pay_min":     None,
        "description": entry.get("summary", "")[:500] or None,
        "tags":        ["translation", "language", "freelance"],
        "posted_at":   posted_at,
        "fetched_at":  datetime.now(timezone.utc).isoformat(),
        "score":       0,
    }


def fetch() -> list[dict]:
    rss_url = os.getenv("PROZ_RSS_URL")
    if not rss_url:
        return []  # optional source — skip silently if not configured

    feed = feedparser.parse(rss_url)
    return [_map(e) for e in feed.entries]


if __name__ == "__main__":
    from scraper.core.db import init_db, upsert_jobs, export_json
    from scraper.core.score import score

    jobs = fetch()
    if not jobs:
        print("proz: 0 jobs (PROZ_RSS_URL not set or feed empty)")
    else:
        for job in jobs:
            job["score"] = score(job)
        conn = init_db("data/jobs.db")
        n = upsert_jobs(conn, jobs)
        export_json(conn, "data/jobs.json")
        print(f"proz: {n} jobs upserted — scores {min(j['score'] for j in jobs)}–{max(j['score'] for j in jobs)}")
