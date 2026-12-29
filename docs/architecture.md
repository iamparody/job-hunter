# Architecture

## System Overview

```
┌─────────────────────────────────────┐
│  Python Scraper (scraper/)          │
│  runs on schedule (GitHub Actions   │
│  or Vercel Cron every 4h)           │
│                                     │
│  himalayas.py ──┐                   │
│  weworkremotely.py ─┤               │
│  dataannotation.py ─┼─► score.py   │
│  aggregators.py ───┘       │        │
│                             ▼       │
│              supabase_client.py     │
└─────────────────┬───────────────────┘
                  │ upsert jobs
                  ▼
        ┌──────────────────┐
        │   Supabase       │
        │   jobs table     │
        │   (PostgreSQL)   │
        └────────┬─────────┘
                 │ SELECT (server-side)
                 ▼
┌────────────────────────────────────┐
│  Astro Frontend (web/)             │
│  deployed on Vercel                │
│                                    │
│  index.astro                       │
│    ├── FilterSidebar.astro         │
│    ├── JobCard.astro (×N)          │
│    └── client JS (filter/sort)     │
└────────────────────────────────────┘
```

## Job Schema (Python dict → Supabase row)

```python
{
    "id":          str,       # sha256(title + company + source)[:16] — dedup key
    "title":       str,
    "company":     str,       # nullable
    "source":      str,       # "himalayas" | "wwr" | "dataannotation" | "aggregator"
    "url":         str,
    "pay_text":    str,       # raw string: "$25–$50/hr"
    "pay_min":     int,       # parsed lower bound in $/hr, nullable
    "description": str,       # nullable, may be truncated to 1000 chars
    "tags":        list[str], # stored as JSONB in Supabase
    "posted_at":   str,       # UTC ISO-8601, nullable (some sources don't publish date)
    "fetched_at":  str,       # UTC ISO-8601, set by scraper on each run
    "score":       int,       # 0–10
}
```

## Supabase SQL (run once to set up)

```sql
CREATE TABLE IF NOT EXISTS jobs (
    id          TEXT PRIMARY KEY,
    title       TEXT NOT NULL,
    company     TEXT,
    source      TEXT NOT NULL,
    url         TEXT NOT NULL UNIQUE,
    pay_text    TEXT,
    pay_min     INTEGER,
    description TEXT,
    tags        JSONB DEFAULT '[]',
    posted_at   TIMESTAMPTZ,
    fetched_at  TIMESTAMPTZ NOT NULL,
    score       INTEGER NOT NULL DEFAULT 0
);

-- Index for common filter queries
CREATE INDEX idx_jobs_score   ON jobs (score DESC);
CREATE INDEX idx_jobs_source  ON jobs (source);
CREATE INDEX idx_jobs_pay_min ON jobs (pay_min);
CREATE INDEX idx_jobs_fetched ON jobs (fetched_at DESC);

-- RLS: anon can read, only service role can write
ALTER TABLE jobs ENABLE ROW LEVEL SECURITY;
CREATE POLICY "public read" ON jobs FOR SELECT USING (true);
```

## Scraper Flow

```python
# main.py pseudocode
sources = [himalayas, weworkremotely, dataannotation, aggregators]
all_jobs = []

for scraper in sources:
    jobs = scraper.fetch()       # returns list[dict]
    for job in jobs:
        job["score"] = score(job)
    all_jobs.extend(jobs)

supabase_client.upsert(all_jobs)  # ON CONFLICT (id) DO UPDATE
```

## Frontend Filter Flow

```
User visits /
    → Astro fetches jobs from Supabase server-side (default: score >= 5, limit 100)
    → Renders job cards + filter sidebar

User changes filter
    → Client JS reads filter state
    → Updates URL query params
    → Fetches filtered jobs from Supabase via /api/jobs endpoint
    → Re-renders job cards
```

## Key Decisions

| Decision | Chosen | Reason |
|---|---|---|
| Supabase over SQLite | Supabase | Hosted, works with Astro SSR on Vercel, same pattern as peerpal-blog |
| No React in frontend | Vanilla JS | Filter/sort is simple DOM; no framework overhead for MVP |
| Server-side Supabase queries | Astro server mode | Never expose service key; faster initial load |
| Scraper separate from frontend | `scraper/` dir | Different deploy target, different runtime, different schedule |
| Dedup on title+company+source | Not URL | Same job reposts with different URLs across sources |
| Score on scrape, store in DB | Not on render | Filtering by score requires it in DB; no recompute on each request |
