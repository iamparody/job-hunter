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

from scraper.core.db import init_db, upsert_jobs, export_json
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
)

DB_PATH       = "data/jobs.db"
JSON_PATH     = "data/jobs.json"
LAST_RUN_PATH = "data/last_run.json"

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
    errors = []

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
            elapsed = round(time.time() - t0, 1)
            scores = [j["score"] for j in jobs] or [0]
            print(f"  [{name}] {n} jobs  score {min(scores)}–{max(scores)}  ({elapsed}s)")

            last_run[name] = datetime.now(timezone.utc).isoformat()

        except Exception as e:
            errors.append((name, str(e)))
            print(f"  [{name}] FAILED — {e}")
            traceback.print_exc()

        time.sleep(1)

    export_json(conn, JSON_PATH)
    _save_last_run(last_run)

    elapsed_total = round((datetime.now(timezone.utc) - now).total_seconds(), 1)
    print(f"\nDone — {total_new} jobs upserted, exported to {JSON_PATH} ({elapsed_total}s)")

    if errors:
        print(f"\nFailed scrapers ({len(errors)}):")
        for name, err in errors:
            print(f"  {name}: {err}")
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
