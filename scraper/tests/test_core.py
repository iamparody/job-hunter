"""Tests for core scoring and DB logic. Run with: python -m pytest scraper/tests/"""
import json
import os
import sqlite3
import tempfile

import pytest

from scraper.core.score import score, parse_pay
from scraper.core.db import init_db, upsert_jobs, export_json
from datetime import datetime, timezone, timedelta


# ── pay parsing ──────────────────────────────────────────────────────────────

def test_parse_pay_simple():
    assert parse_pay("$50/hr") == 50

def test_parse_pay_range():
    assert parse_pay("$25–$50/hr") == 25

def test_parse_pay_up_to_plus():
    assert parse_pay("Up to $150+/hr") == 150

def test_parse_pay_comma():
    assert parse_pay("$1,500/month") == 1500

def test_parse_pay_none():
    assert parse_pay(None) is None

def test_parse_pay_no_dollar():
    assert parse_pay("competitive salary") is None


# ── scoring ───────────────────────────────────────────────────────────────────

def _job(**kwargs):
    base = {
        "title": "Remote Contract Role",
        "company": "Acme",
        "source": "himalayas",
        "pay_text": None,
        "description": "A solid remote contract role with clear requirements.",
        "tags": [],
        "posted_at": None,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }
    base.update(kwargs)
    return base

def test_score_clamped_max():
    job = _job(
        pay_text="$100/hr",
        tags=["contract"],
        posted_at=(datetime.now(timezone.utc) - timedelta(hours=1)).isoformat(),
    )
    assert score(job) <= 10

def test_score_clamped_min():
    job = _job(
        source="aggregator",
        company=None,
        description="x",
        pay_text=None,
        title="Unlimited earnings opportunity guaranteed income",
    )
    assert score(job) == 0

def test_score_freshness_24h():
    recent = (datetime.now(timezone.utc) - timedelta(hours=5)).isoformat()
    stale = (datetime.now(timezone.utc) - timedelta(days=10)).isoformat()
    assert score(_job(posted_at=recent)) > score(_job(posted_at=stale))

def test_score_null_posted_at_no_crash():
    assert isinstance(score(_job(posted_at=None)), int)

def test_score_pay_bonus():
    with_pay = score(_job(pay_text="$50/hr"))
    without_pay = score(_job(pay_text=None))
    assert with_pay > without_pay

def test_score_pay_above_30_bonus():
    high = score(_job(pay_text="$50/hr"))
    low = score(_job(pay_text="$20/hr"))
    assert high > low

def test_score_scam_penalty():
    clean = score(_job(title="Freelance Writer"))
    scam = score(_job(title="Unlimited earnings, be your own boss"))
    assert clean > scam

def test_score_source_tier():
    tier1 = score(_job(source="himalayas"))
    tier3 = score(_job(source="aggregator"))
    assert tier1 > tier3

def test_score_no_description_penalty():
    with_desc = score(_job(description="A solid remote contract role with clear requirements and details."))
    no_desc = score(_job(description=""))
    assert with_desc > no_desc


# ── db ────────────────────────────────────────────────────────────────────────

@pytest.fixture
def tmp_db():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        path = f.name
    conn = init_db(path)
    yield conn, path
    conn.close()
    os.unlink(path)

def _make_job(id="job001", source="himalayas"):
    return {
        "id": id, "title": "Test Role", "company": "Corp",
        "source": source, "url": "https://example.com/1",
        "pay_text": "$50/hr", "pay_min": 50,
        "description": "Test description", "tags": ["remote"],
        "posted_at": None,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "score": 6,
    }

def test_upsert_inserts(tmp_db):
    conn, _ = tmp_db
    n = upsert_jobs(conn, [_make_job()])
    assert n == 1
    assert conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0] == 1

def test_upsert_deduplicates(tmp_db):
    conn, _ = tmp_db
    upsert_jobs(conn, [_make_job()])
    upsert_jobs(conn, [_make_job()])  # same id — should update, not duplicate
    assert conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0] == 1

def test_export_json(tmp_db):
    conn, db_path = tmp_db
    upsert_jobs(conn, [_make_job()])
    out = db_path.replace(".db", ".json")
    export_json(conn, out)
    data = json.load(open(out))
    assert len(data["jobs"]) == 1
    assert data["jobs"][0]["tags"] == ["remote"]
    os.unlink(out)

def test_tags_serialised_as_list(tmp_db):
    conn, db_path = tmp_db
    upsert_jobs(conn, [_make_job()])
    out = db_path.replace(".db", ".json")
    export_json(conn, out)
    data = json.load(open(out))
    assert isinstance(data["jobs"][0]["tags"], list)
    os.unlink(out)
