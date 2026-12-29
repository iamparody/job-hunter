import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    id               TEXT PRIMARY KEY,
    title            TEXT NOT NULL,
    description      TEXT,
    url              TEXT NOT NULL,
    start_at         TEXT,
    end_at           TEXT,
    venue            TEXT,
    city             TEXT,
    is_online        INTEGER DEFAULT 0,
    is_free          INTEGER DEFAULT 1,
    price            REAL,
    spots_remaining  INTEGER,
    organizer        TEXT,
    category         TEXT,
    source           TEXT NOT NULL,
    fetched_at       TEXT NOT NULL,
    score            INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_events_start  ON events (start_at ASC);
CREATE INDEX IF NOT EXISTS idx_events_source ON events (source);

CREATE TABLE IF NOT EXISTS jobs (
    id          TEXT PRIMARY KEY,
    title       TEXT NOT NULL,
    company     TEXT,
    source      TEXT NOT NULL,
    url         TEXT NOT NULL,
    pay_text    TEXT,
    pay_min     INTEGER,
    description TEXT,
    tags        TEXT,
    location    TEXT,
    posted_at   TEXT,
    fetched_at  TEXT NOT NULL,
    score       INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_jobs_score   ON jobs (score DESC);
CREATE INDEX IF NOT EXISTS idx_jobs_source  ON jobs (source);
CREATE INDEX IF NOT EXISTS idx_jobs_pay_min ON jobs (pay_min);
CREATE INDEX IF NOT EXISTS idx_jobs_fetched ON jobs (fetched_at DESC);
"""


def init_db(db_path: str) -> sqlite3.Connection:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA)
    # migrate existing DBs that predate the location column
    try:
        conn.execute("ALTER TABLE jobs ADD COLUMN location TEXT")
        conn.commit()
    except sqlite3.OperationalError:
        pass
    return conn


def upsert_jobs(conn: sqlite3.Connection, jobs: list[dict]) -> int:
    sql = """
    INSERT INTO jobs (id, title, company, source, url, pay_text, pay_min,
                      description, tags, location, posted_at, fetched_at, score)
    VALUES (:id, :title, :company, :source, :url, :pay_text, :pay_min,
            :description, :tags, :location, :posted_at, :fetched_at, :score)
    ON CONFLICT(id) DO UPDATE SET
        fetched_at  = excluded.fetched_at,
        score       = excluded.score,
        pay_text    = excluded.pay_text,
        pay_min     = excluded.pay_min,
        location    = excluded.location,
        description = excluded.description
    """
    rows = [dict(job, tags=json.dumps(job.get("tags") or []), location=job.get("location")) for job in jobs]
    conn.executemany(sql, rows)
    conn.commit()
    return len(rows)


def upsert_events(conn: sqlite3.Connection, events: list[dict]) -> int:
    sql = """
    INSERT INTO events (id, title, description, url, start_at, end_at, venue, city,
                        is_online, is_free, price, spots_remaining, organizer,
                        category, source, fetched_at, score)
    VALUES (:id, :title, :description, :url, :start_at, :end_at, :venue, :city,
            :is_online, :is_free, :price, :spots_remaining, :organizer,
            :category, :source, :fetched_at, :score)
    ON CONFLICT(id) DO UPDATE SET
        fetched_at      = excluded.fetched_at,
        score           = excluded.score,
        spots_remaining = excluded.spots_remaining
    """
    conn.executemany(sql, events)
    conn.commit()
    return len(events)


def write_jobs_json(jobs: list[dict], json_path: str) -> None:
    """Write jobs from the current run to JSON (sorted by score desc)."""
    sorted_jobs = sorted(jobs, key=lambda j: j.get("score", 0), reverse=True)
    Path(json_path).parent.mkdir(parents=True, exist_ok=True)
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(
            {"generated_at": datetime.now(timezone.utc).isoformat(), "jobs": sorted_jobs},
            f, indent=2,
        )


def write_events_json(events: list[dict], json_path: str) -> None:
    """Write upcoming events from the current run to JSON (sorted by start_at asc)."""
    now = datetime.now(timezone.utc).isoformat()
    upcoming = [e for e in events if (e.get("start_at") or "") >= now[:10]]
    upcoming.sort(key=lambda e: e.get("start_at") or "")
    Path(json_path).parent.mkdir(parents=True, exist_ok=True)
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(
            {"generated_at": datetime.now(timezone.utc).isoformat(), "events": upcoming},
            f, indent=2,
        )


def export_json(conn: sqlite3.Connection, json_path: str, limit: int = 500) -> None:
    conn.row_factory = sqlite3.Row
    cur = conn.execute(
        "SELECT * FROM jobs ORDER BY score DESC, fetched_at DESC LIMIT ?", (limit,)
    )
    jobs = []
    for row in cur:
        job = dict(row)
        job["tags"] = json.loads(job["tags"] or "[]")
        jobs.append(job)
    conn.row_factory = None

    Path(json_path).parent.mkdir(parents=True, exist_ok=True)
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(
            {"generated_at": datetime.now(timezone.utc).isoformat(), "jobs": jobs},
            f,
            indent=2,
        )
