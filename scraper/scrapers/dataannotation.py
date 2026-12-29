import hashlib
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup

SOURCE = "dataannotation"
LIST_URL = "https://www.dataannotation.tech/job-board-landings/list"
BASE_URL = "https://www.dataannotation.tech"
HEADERS = {"User-Agent": "Mozilla/5.0"}


def _job_id(title: str) -> str:
    key = f"{title}|DataAnnotation|{SOURCE}"
    return hashlib.sha256(key.encode()).hexdigest()[:16]


def fetch() -> list[dict]:
    resp = requests.get(LIST_URL, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "lxml")

    jobs, seen = [], set()
    fetched_at = datetime.now(timezone.utc).isoformat()

    # each job is an <a class="jb-card jb-item"> with data-domain attribute
    for card in soup.select("a.jb-item[href]"):
        href = card["href"]
        if "/job-board/" not in href:
            continue

        title_el = card.select_one("h2, h3")
        if not title_el:
            continue
        title = title_el.get_text(strip=True)
        if not title:
            continue

        category = card.get("data-domain") or ""
        rate_el  = card.select_one(".rate")
        pay_text = rate_el.get_text(" ", strip=True).strip() if rate_el else None

        url = href if href.startswith("http") else BASE_URL + href
        tags = ["ai-training", "remote", "contract"]
        if category:
            tags.insert(0, category.lower())

        job_id = _job_id(title)
        if job_id in seen:
            continue
        seen.add(job_id)

        jobs.append({
            "id":          job_id,
            "title":       title,
            "company":     "DataAnnotation",
            "source":      SOURCE,
            "url":         url,
            "pay_text":    pay_text,
            "pay_min":     None,
            "description": f"{title} — AI training task on DataAnnotation. Remote, flexible hours, {category} domain.",
            "tags":        tags,
            "posted_at":   None,
            "fetched_at":  fetched_at,
            "score":       0,
        })

    return jobs


if __name__ == "__main__":
    from scraper.core.db import init_db, upsert_jobs, export_json
    from scraper.core.score import score, parse_pay

    jobs = fetch()
    for job in jobs:
        job["pay_min"] = parse_pay(job["pay_text"])
        job["score"] = score(job)

    conn = init_db("data/jobs.db")
    # clear stale garbled rows first
    conn.execute("DELETE FROM jobs WHERE source = 'dataannotation'")
    conn.commit()
    n = upsert_jobs(conn, jobs)
    export_json(conn, "data/jobs.json")
    sample = jobs[:2]
    for j in sample:
        print(f"  title: {j['title']}")
        print(f"  pay:   {j['pay_text']}")
        print(f"  tags:  {j['tags']}")
        print()
    print(f"dataannotation: {n} jobs upserted — scores {min(j['score'] for j in jobs)}–{max(j['score'] for j in jobs)}")
