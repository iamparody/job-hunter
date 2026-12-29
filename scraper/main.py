"""
Run all scrapers, score, upsert to SQLite, export jobs.json.
Usage:
  python -m scraper.main          # all sources
  python -m scraper.main --fast   # skip Firecrawl sources (saves credits)
"""
import argparse
import json
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

from scraper.core.db import init_db, upsert_jobs, upsert_events, write_jobs_json, write_events_json
from scraper.core.notify import notify_jobs, notify_events, notify_weekly_summary, notify_failure
from scraper.core.score import score, parse_pay
from scraper.scrapers import (
    himalayas,
    weworkremotely,
    dataannotation,
    problogger,
    mercor,
    alignerr,
    oneforma,
    aggregators,
    proz,
    luma,
    techgroupkenya,
)

DB_PATH         = "data/jobs.db"
JSON_PATH       = "data/jobs.json"
EVENTS_JSON_PATH = "data/events.json"
LAST_RUN_PATH   = "data/last_run.json"

EVENT_SCRAPERS = [
    ("luma",           luma.scrape),
    ("techgroupkenya", techgroupkenya.scrape),
]

# Sources that consume Firecrawl credits (1 credit each per run)
FIRECRAWL_SOURCES = {"problogger", "mercor", "oneforma", "aggregators"}
# Low-yield sources (≤6 jobs each): skip by default, include with --weekly
WEEKLY_SCRAPERS = {"problogger", "oneforma"}
# Safe minimum interval between Firecrawl runs (4h = 720 credits/month on free tier)
FIRECRAWL_MIN_INTERVAL_MIN = 240

SCRAPERS = [
    ("himalayas",      himalayas.fetch),
    ("wwr",            weworkremotely.fetch),
    ("dataannotation", dataannotation.fetch),
    ("alignerr",       alignerr.fetch),
    ("problogger",     problogger.fetch),
    ("mercor",         mercor.fetch),
    ("oneforma",       oneforma.fetch),
    ("aggregators",    aggregators.fetch),
    ("proz",           proz.fetch),
]


def _load_last_run() -> dict:
    p = Path(LAST_RUN_PATH)
    if p.exists():
        try:
            return json.loads(p.read_text())
        except Exception:
            pass
    return {}


def _save_last_run(data: dict) -> None:
    Path(LAST_RUN_PATH).parent.mkdir(parents=True, exist_ok=True)
    Path(LAST_RUN_PATH).write_text(json.dumps(data, indent=2))


def run(fast: bool = False, weekly: bool = False):
    now = datetime.now(timezone.utc)
    last_run = _load_last_run()

    conn = init_db(DB_PATH)
    total_new = 0
    errors       = []
    fc_calls     = 0
    run_jobs:  list[dict] = []
    run_events: list[dict] = []

    for name, fetch_fn in SCRAPERS:
        # --fast: skip Firecrawl; default: skip low-yield weekly scrapers unless --weekly
        if fast and name in FIRECRAWL_SOURCES:
            print(f"  [{name}] skipped (--fast)")
            continue
        if not weekly and name in WEEKLY_SCRAPERS:
            print(f"  [{name}] skipped (low-yield, use --weekly to include)")
            continue
            print(f"  [{name}] skipped (--fast)")
            continue

        # Rate limit warning: show age since last Firecrawl run
        if name in FIRECRAWL_SOURCES and name in last_run:
            age_min = (now - datetime.fromisoformat(last_run[name])).total_seconds() / 60
            if age_min < FIRECRAWL_MIN_INTERVAL_MIN:
                remaining = int(FIRECRAWL_MIN_INTERVAL_MIN - age_min)
                print(f"  [{name}] ⚠ ran {int(age_min)}m ago — safe interval is {FIRECRAWL_MIN_INTERVAL_MIN}m "
                      f"({remaining}m remaining). Use --fast to skip Firecrawl sources.")

        try:
            t0 = time.time()
            jobs = fetch_fn()

            for job in jobs:
                if not job.get("pay_min"):
                    job["pay_min"] = parse_pay(job.get("pay_text"))
                job["score"] = score(job)

            n = upsert_jobs(conn, jobs)
            total_new += n
            run_jobs.extend(jobs)
            elapsed = round(time.time() - t0, 1)
            scores = [j["score"] for j in jobs] or [0]
            print(f"  [{name}] {n} jobs  score {min(scores)}–{max(scores)}  ({elapsed}s)")

            last_run[name] = datetime.now(timezone.utc).isoformat()
            if name in FIRECRAWL_SOURCES:
                fc_calls += 1

        except Exception as e:
            errors.append((name, str(e)))
            print(f"  [{name}] FAILED — {e}")
            traceback.print_exc()

        time.sleep(1)

    # ── events ──────────────────────────────────────────────────────────
    print("\nEvents:")
    for name, scrape_fn in EVENT_SCRAPERS:
        try:
            t0 = time.time()
            events = scrape_fn()
            upsert_events(conn, events)
            run_events.extend(events)
            elapsed = round(time.time() - t0, 1)
            print(f"  [{name}] {len(events)} events ({elapsed}s)")
        except Exception as e:
            errors.append((name, str(e)))
            print(f"  [{name}] FAILED — {e}")
        time.sleep(1)

    # ── export ──────────────────────────────────────────────────────────
    # Export only from this run — expired/removed listings naturally drop off
    write_jobs_json(run_jobs, JSON_PATH)
    write_events_json(run_events, EVENTS_JSON_PATH)
    _save_last_run(last_run)

    # ── notifications ───────────────────────────────────────────────────
    is_sunday = datetime.now(timezone.utc).weekday() == 6
    if is_sunday:
        notify_weekly_summary(run_jobs, run_events)
    else:
        notify_jobs(run_jobs)
        notify_events(run_events)

    elapsed_total = round((datetime.now(timezone.utc) - now).total_seconds(), 1)
    fc_note = f"  Firecrawl: {fc_calls} credit{'s' if fc_calls != 1 else ''} used this run" if fc_calls else ""
    print(f"\nDone — {len(run_jobs)} jobs, {len(run_events)} events exported ({elapsed_total}s){fc_note and chr(10) + fc_note}")

    if errors:
        print(f"\nFailed scrapers ({len(errors)}):")
        for name, err in errors:
            print(f"  {name}: {err}")
        notify_failure(errors)
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Job Hunter scraper")
    parser.add_argument("--fast", action="store_true",
                        help=f"Skip all Firecrawl sources. Saves ~4 credits per run.")
    parser.add_argument("--weekly", action="store_true",
                        help=f"Include low-yield sources ({', '.join(sorted(WEEKLY_SCRAPERS))}) "
                             f"skipped by default.")
    args = parser.parse_args()

    flags = " ".join(f"[{f}]" for f in (["fast"] if args.fast else []) + (["weekly"] if args.weekly else []))
    print(f"Job Hunter — {datetime.now().strftime('%Y-%m-%d %H:%M')} {flags}\n")
    run(fast=args.fast, weekly=args.weekly)
