import hashlib
import os
import time
from datetime import datetime, timezone

import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://himalayas.app/jobs/api"
HEADERS = {"Accept": "application/json"}
SOURCE = "himalayas"


def _to_iso(val) -> str | None:
    if val is None:
        return None
    if isinstance(val, (int, float)):
        return datetime.fromtimestamp(val, tz=timezone.utc).isoformat()
    return str(val)


def _job_id(job: dict) -> str:
    key = f"{job.get('title', '')}|{job.get('companyName', '')}|{SOURCE}"
    return hashlib.sha256(key.encode()).hexdigest()[:16]


_CURRENCY = {"USD": "$", "GBP": "£", "EUR": "€", "CAD": "CA$", "AUD": "A$"}
_ANNUAL = {"yearly", "annual", "annually", "year"}


def _map(raw: dict) -> dict:
    pay_min = raw.get("minSalary")
    pay_max = raw.get("maxSalary")
    period = raw.get("salaryPeriod", "")

    if pay_min and period.lower() in _ANNUAL:
        # convert annual to approx hourly (2080 hrs/yr)
        pay_min = round(pay_min / 2080)
        pay_max = round(pay_max / 2080) if pay_max else None

    pay_text = None
    if pay_min:
        sym = _CURRENCY.get(str(raw.get("currency", "$")).upper(), "$")
        pay_text = f"{sym}{pay_min}" + (f"-{sym}{pay_max}" if pay_max else "") + "/hr"

    tags = (raw.get("categories") or []) + (raw.get("seniority") or [])
    restrictions = raw.get("locationRestrictions") or []
    location = ", ".join(restrictions) if restrictions else None

    return {
        "id":          _job_id(raw),
        "title":       raw.get("title", "").strip(),
        "company":     raw.get("companyName"),
        "source":      SOURCE,
        "url":         raw.get("applicationLink") or raw.get("guid", ""),
        "pay_text":    pay_text,
        "pay_min":     pay_min,
        "description": raw.get("excerpt") or raw.get("description"),
        "tags":        tags,
        "location":    location,
        "posted_at":   _to_iso(raw.get("pubDate")),
        "fetched_at":  datetime.now(timezone.utc).isoformat(),
        "score":       0,
    }


def fetch(max_pages: int = 10) -> list[dict]:
    api_key = os.getenv("HIMALAYAS_API_KEY")
    if api_key:
        HEADERS["Authorization"] = f"Bearer {api_key}"

    jobs, cursor = [], None
    for _ in range(max_pages):
        params = {"limit": 20, "sort": "recent"}
        if cursor:
            params["cursor"] = cursor

        resp = requests.get(BASE_URL, headers=HEADERS, params=params, timeout=15)
        resp.raise_for_status()
        data = resp.json()

        for raw in data.get("jobs", []):
            jobs.append(_map(raw))

        cursor = data.get("nextCursor")
        if not cursor:
            break
        time.sleep(1)

    return jobs


if __name__ == "__main__":
    from scraper.core.db import init_db, upsert_jobs, export_json
    from scraper.core.score import score, parse_pay

    jobs = fetch(max_pages=3)
    for job in jobs:
        job["pay_min"] = parse_pay(job["pay_text"]) if not job["pay_min"] else job["pay_min"]
        job["score"] = score(job)

    conn = init_db("data/jobs.db")
    n = upsert_jobs(conn, jobs)
    export_json(conn, "data/jobs.json")
    print(f"himalayas: {n} jobs upserted — scores {min(j['score'] for j in jobs)}–{max(j['score'] for j in jobs)}")
