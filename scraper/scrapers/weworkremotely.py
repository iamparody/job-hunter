import hashlib
import time
from datetime import datetime, timezone

import feedparser

SOURCE = "wwr"

FEEDS = [
    "https://weworkremotely.com/remote-jobs.rss",
    "https://weworkremotely.com/remote-jobs/categories/customer-support.rss",
    "https://weworkremotely.com/remote-jobs/categories/design.rss",
    "https://weworkremotely.com/remote-jobs/categories/full-stack-programming.rss",
    "https://weworkremotely.com/remote-jobs/categories/front-end-programming.rss",
    "https://weworkremotely.com/remote-jobs/categories/back-end-programming.rss",
    "https://weworkremotely.com/remote-jobs/categories/devops-sysadmin.rss",
    "https://weworkremotely.com/remote-jobs/categories/management-and-finance.rss",
    "https://weworkremotely.com/remote-jobs/categories/product.rss",
    "https://weworkremotely.com/remote-jobs/categories/sales-and-marketing.rss",
    "https://weworkremotely.com/remote-jobs/categories/all-other-remote.rss",
]


def _job_id(title: str, company: str) -> str:
    key = f"{title}|{company}|{SOURCE}"
    return hashlib.sha256(key.encode()).hexdigest()[:16]


def _split_title(raw_title: str) -> tuple[str, str]:
    # trap 1: "Company: Job Title" — split on first colon only
    parts = raw_title.split(": ", 1)
    if len(parts) == 2:
        return parts[0].strip(), parts[1].strip()
    return "", raw_title.strip()


def _map(entry: feedparser.FeedParserDict) -> dict:
    company, title = _split_title(entry.get("title", ""))

    # trap 3: ignore `region` field — it's employer HQ, not job location
    # trap 4: feedparser auto-decodes HTML entities — use .get() not raw XML

    tags = []
    for tag in entry.get("tags", []):
        term = tag.get("term", "").strip()
        if term:
            tags.append(term)

    published = entry.get("published")
    posted_at = None
    if published:
        try:
            from email.utils import parsedate_to_datetime
            posted_at = parsedate_to_datetime(published).astimezone(timezone.utc).isoformat()
        except Exception:
            pass

    return {
        "id":          _job_id(title, company),
        "title":       title,
        "company":     company or None,
        "source":      SOURCE,
        "url":         entry.get("link", ""),
        "pay_text":    None,  # WWR doesn't publish pay in RSS
        "pay_min":     None,
        "description": entry.get("summary", "")[:1000] or None,
        "tags":        tags,
        "posted_at":   posted_at,
        "fetched_at":  datetime.now(timezone.utc).isoformat(),
        "score":       0,
    }


def fetch() -> list[dict]:
    seen, jobs = set(), []
    for url in FEEDS:
        feed = feedparser.parse(url)
        for entry in feed.entries:
            job = _map(entry)
            if job["id"] not in seen:
                seen.add(job["id"])
                jobs.append(job)
        time.sleep(1)
    return jobs


if __name__ == "__main__":
    from scraper.core.db import init_db, upsert_jobs, export_json
    from scraper.core.score import score

    jobs = fetch()
    for job in jobs:
        job["score"] = score(job)

    conn = init_db("data/jobs.db")
    n = upsert_jobs(conn, jobs)
    export_json(conn, "data/jobs.json")

    # verify trap 1: no raw "Company: Title" strings remain
    bad = [j for j in jobs if ": " in j["title"] and not j["company"]]
    assert not bad, f"title split failed on {len(bad)} jobs"
    print(f"wwr: {n} jobs upserted — scores {min(j['score'] for j in jobs)}–{max(j['score'] for j in jobs)}")
