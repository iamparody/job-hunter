import hashlib
import re
from datetime import datetime, timezone

from scraper.core.fc import scrape

SOURCE = "oneforma"
URL = "https://www.oneforma.com/projects/country/remote/"

# matches: [**Title** \n\nDescription\n\nDate](url)
_JOB_RE = re.compile(
    r'\[\*\*(.+?)\*\*\s*\\?\s*\n+(.*?)\n+([\w]+ \d+, \d{4})\]\((https://www\.oneforma\.com[^\)]+)\)',
    re.DOTALL,
)


def _job_id(title: str) -> str:
    key = f"{title}|OneForma|{SOURCE}"
    return hashlib.sha256(key.encode()).hexdigest()[:16]


def fetch() -> list[dict]:
    md = scrape(URL)
    fetched_at = datetime.now(timezone.utc).isoformat()
    jobs, seen = [], set()

    for m in _JOB_RE.finditer(md):
        title = m.group(1).strip()
        description = m.group(2).strip()
        date_str = m.group(3).strip()
        url = m.group(4)

        # parse date e.g. "October 19, 2026"
        posted_at = None
        try:
            from datetime import datetime as dt
            posted_at = dt.strptime(date_str, "%B %d, %Y").replace(tzinfo=timezone.utc).isoformat()
        except ValueError:
            pass

        job_id = _job_id(title)
        if job_id in seen:
            continue
        seen.add(job_id)

        jobs.append({
            "id":          job_id,
            "title":       title,
            "company":     "OneForma",
            "source":      SOURCE,
            "url":         url,
            "pay_text":    None,
            "pay_min":     None,
            "description": description[:500],
            "tags":        ["translation", "ai-training", "remote", "contract"],
            "posted_at":   posted_at,
            "fetched_at":  fetched_at,
            "score":       0,
        })

    return jobs


if __name__ == "__main__":
    from scraper.core.db import init_db, upsert_jobs, export_json
    from scraper.core.score import score

    jobs = fetch()
    if not jobs:
        print("oneforma: 0 jobs — markdown pattern may have changed")
    else:
        for job in jobs:
            job["score"] = score(job)
        conn = init_db("data/jobs.db")
        n = upsert_jobs(conn, jobs)
        export_json(conn, "data/jobs.json")
        print(f"oneforma: {n} jobs upserted — scores {min(j['score'] for j in jobs)}–{max(j['score'] for j in jobs)}")
