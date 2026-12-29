import hashlib
import re
from datetime import datetime, timezone

from scraper.core.fc import scrape

SOURCE = "aggregator"
URL = "https://aitraining.jobs/platforms/outlier-scale-ai"

# matches: [Title](https://aitraining.jobs/go/uuid)
_JOB_RE = re.compile(
    r'\[([^\]]+)\]\((https://aitraining\.jobs/go/[^\)]+)\)',
)
_PAY_RE = re.compile(r'up\s+to\s+\$?([\d,]+)|\$([\d,]+)\s*[-–]\s*\$?([\d,]+)', re.IGNORECASE)


def _job_id(title: str, url: str) -> str:
    key = f"{title}|{url}|{SOURCE}"
    return hashlib.sha256(key.encode()).hexdigest()[:16]


def fetch() -> list[dict]:
    md = scrape(URL)
    fetched_at = datetime.now(timezone.utc).isoformat()
    jobs, seen = [], set()

    for m in _JOB_RE.finditer(md):
        title = m.group(1).strip()
        url = m.group(2)

        # grab surrounding text for pay
        start = max(0, m.start() - 100)
        context = md[start: m.end() + 100]
        pay_text = None
        pay_min = None
        pm = _PAY_RE.search(context)
        if pm:
            if pm.group(1):
                pay_min = int(pm.group(1).replace(",", ""))
                pay_text = f"up to ${pay_min}/hr"
            elif pm.group(2):
                pay_min = int(pm.group(2).replace(",", ""))
                pay_max = pm.group(3)
                pay_text = f"${pay_min}–${pay_max}/hr" if pay_max else f"${pay_min}/hr"

        # real job titles end with "(opens the job details)" — skip everything else
        if "(opens the job details)" not in title:
            continue

        # strip the suffix
        title = title.replace("(opens the job details)", "").strip()

        # dedup by URL — same URL = same job regardless of anchor text
        if url in seen:
            continue
        seen.add(url)

        jobs.append({
            "id":          _job_id(title, url),
            "title":       title,
            "company":     "Outlier (via aitraining.jobs)",
            "source":      SOURCE,
            "url":         url,
            "pay_text":    pay_text,
            "pay_min":     pay_min,
            "description": f"{title} — AI training contract via Outlier/Scale AI.",
            "tags":        ["ai-training", "outlier", "remote", "contract"],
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
        print("aggregators: 0 jobs — check page or pattern")
    else:
        for job in jobs:
            job["score"] = score(job)
        conn = init_db("data/jobs.db")
        n = upsert_jobs(conn, jobs)
        export_json(conn, "data/jobs.json")
        print(f"aggregators: {n} jobs upserted — scores {min(j['score'] for j in jobs)}–{max(j['score'] for j in jobs)}")
