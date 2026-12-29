import hashlib
import time
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup

SOURCE = "alignerr"
JOBS_URL = "https://alignerr.com/jobs"
HEADERS = {"User-Agent": "Mozilla/5.0"}


def _job_id(title: str, url: str) -> str:
    key = f"{title}|{url}|{SOURCE}"
    return hashlib.sha256(key.encode()).hexdigest()[:16]


def fetch() -> list[dict]:
    resp = requests.get(JOBS_URL, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "lxml")

    jobs = []
    fetched_at = datetime.now(timezone.utc).isoformat()

    for card in soup.find_all("a", href=True):
        href = card["href"]
        if "/jobs/" not in href or href == "/jobs":
            continue

        url = href if href.startswith("http") else f"https://alignerr.com{href}"

        title_el = card.find(["h2", "h3", "h4"]) or card
        title = title_el.get_text(strip=True)
        if not title or len(title) < 3:
            continue

        # pay range is typically in the card text e.g. "$90-120/hr"
        card_text = card.get_text(" ", strip=True)
        pay_text = None
        if "$" in card_text:
            idx = card_text.find("$")
            pay_text = card_text[idx: idx + 20].split()[0].rstrip(",.")

        jobs.append({
            "id":          _job_id(title, url),
            "title":       title,
            "company":     "Alignerr",
            "source":      SOURCE,
            "url":         url,
            "pay_text":    pay_text,
            "pay_min":     None,
            "description": card_text[:500] or None,
            "tags":        ["ai-training", "remote", "contract"],
            "posted_at":   None,
            "fetched_at":  fetched_at,
            "score":       0,
        })

    seen, unique = set(), []
    for job in jobs:
        if job["id"] not in seen:
            seen.add(job["id"])
            unique.append(job)
    return unique


if __name__ == "__main__":
    from scraper.core.db import init_db, upsert_jobs, export_json
    from scraper.core.score import score, parse_pay

    jobs = fetch()
    for job in jobs:
        job["pay_min"] = parse_pay(job["pay_text"])
        job["score"] = score(job)

    conn = init_db("data/jobs.db")
    n = upsert_jobs(conn, jobs)
    export_json(conn, "data/jobs.json")
    print(f"alignerr: {n} jobs upserted — scores {min(j['score'] for j in jobs)}–{max(j['score'] for j in jobs)}")
