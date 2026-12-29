import hashlib
import re
from datetime import datetime, timezone

from scraper.core.fc import scrape

SOURCE = "problogger"
URL = "https://problogger.com/jobs/"

# matches: [Title](https://problogger.com/jobs/job/slug/)Company
_JOB_RE = re.compile(
    r'\[([^\]]+)\]\((https://problogger\.com/jobs/job/[^\)]+)\)([^\n]*)',
    re.MULTILINE,
)
_TYPE_RE = re.compile(r'\b(Full-time|Freelance|Contract|Part-time)\b', re.IGNORECASE)


def _job_id(title: str, url: str) -> str:
    key = f"{title}|{url}|{SOURCE}"
    return hashlib.sha256(key.encode()).hexdigest()[:16]


def fetch() -> list[dict]:
    md = scrape(URL)
    fetched_at = datetime.now(timezone.utc).isoformat()
    jobs = []

    for m in _JOB_RE.finditer(md):
        title = m.group(1).strip()
        url = m.group(2).strip()
        company = m.group(3).strip() or None

        # grab the next 3 lines after the match for job type / category
        tail = md[m.end(): m.end() + 200]
        type_m = _TYPE_RE.search(tail)
        job_type = type_m.group(1).lower() if type_m else "freelance"

        jobs.append({
            "id":          _job_id(title, url),
            "title":       title,
            "company":     company,
            "source":      SOURCE,
            "url":         url,
            "pay_text":    None,
            "pay_min":     None,
            "description": f"{title} — {company or 'remote writing role'}.",
            "tags":        ["writing", "content", job_type],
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
        print("problogger: 0 jobs returned")
    else:
        for job in jobs:
            job["score"] = score(job)
        conn = init_db("data/jobs.db")
        n = upsert_jobs(conn, jobs)
        export_json(conn, "data/jobs.json")
        print(f"problogger: {n} jobs upserted — scores {min(j['score'] for j in jobs)}–{max(j['score'] for j in jobs)}")
