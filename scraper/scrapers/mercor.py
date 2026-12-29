import hashlib
import re
from datetime import datetime, timezone

from scraper.core.fc import scrape

SOURCE = "mercor"
URL = "https://work.mercor.com/explore"

# matches: [**Title**\...$X - $Y / hour\...\...(url)
_JOB_RE = re.compile(
    r'\[\*\*(.+?)\*\*.*?\$([\d,]+(?:\s*-\s*\$[\d,]+)?)\s*/\s*(hour|task|project)(.*?)\]\((https://work\.mercor\.com[^\)]+)\)',
    re.DOTALL,
)
_PAY_RE = re.compile(r'\$([\d,]+)(?:\s*-\s*\$?([\d,]+))?')


def _job_id(title: str, url: str) -> str:
    key = f"{title}|{url}|{SOURCE}"
    return hashlib.sha256(key.encode()).hexdigest()[:16]


def _parse_pay(pay_str: str, unit: str) -> tuple[str | None, int | None]:
    m = _PAY_RE.search(pay_str)
    if not m:
        return None, None
    low = int(m.group(1).replace(",", ""))
    high_s = m.group(2)
    high = int(high_s.replace(",", "")) if high_s else None
    if unit == "hour":
        text = f"${low}" + (f"–${high}" if high else "") + "/hr"
        return text, low
    # task/project rates — convert to rough hourly estimate if > $100 (likely not hourly)
    return f"${low}/{unit}", None


def fetch() -> list[dict]:
    md = scrape(URL)
    fetched_at = datetime.now(timezone.utc).isoformat()
    jobs, seen = [], set()

    for m in _JOB_RE.finditer(md):
        title = m.group(1).strip()
        pay_raw = m.group(2)
        unit = m.group(3)
        url = m.group(5)

        pay_text, pay_min = _parse_pay(pay_raw, unit)

        job_id = _job_id(title, url)
        if job_id in seen:
            continue
        seen.add(job_id)

        jobs.append({
            "id":          job_id,
            "title":       title,
            "company":     "Mercor",
            "source":      SOURCE,
            "url":         url,
            "pay_text":    pay_text,
            "pay_min":     pay_min,
            "description": f"{title} — remote contract via Mercor.",
            "tags":        ["ai-training", "remote", "contract"],
            "posted_at":   None,
            "fetched_at":  fetched_at,
            "score":       0,
        })

    return jobs


if __name__ == "__main__":
    from scraper.core.db import init_db, upsert_jobs, export_json
    from scraper.core.score import score

    jobs = fetch()
    if not jobs:
        print("mercor: 0 jobs — markdown pattern may have changed")
    else:
        for job in jobs:
            job["score"] = score(job)
        conn = init_db("data/jobs.db")
        n = upsert_jobs(conn, jobs)
        export_json(conn, "data/jobs.json")
        print(f"mercor: {n} jobs upserted — scores {min(j['score'] for j in jobs)}–{max(j['score'] for j in jobs)}")
