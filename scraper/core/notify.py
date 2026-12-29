"""
Telegram digest notifications.
Reads TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID from env.
Skips silently if either is unset (safe for local runs without creds).
"""
import os
import requests
from datetime import datetime, timezone

_TOKEN   = os.getenv("TELEGRAM_BOT_TOKEN", "")
_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
_API     = f"https://api.telegram.org/bot{_TOKEN}/sendMessage"

SCORE_BADGE = {10: "🟢", 9: "🟢", 8: "🟢", 7: "🟡", 6: "🟡", 5: "🟠"}


def _send(text: str) -> bool:
    """Send one message. Returns True on success, False on failure (never raises)."""
    if not _TOKEN or not _CHAT_ID:
        return False
    try:
        r = requests.post(_API, json={
            "chat_id":    _CHAT_ID,
            "text":       text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }, timeout=10)
        return r.ok
    except Exception as e:
        print(f"[notify] Telegram error: {e}")
        return False


def _chunks(items: list, size: int):
    for i in range(0, len(items), size):
        yield items[i:i + size]


def notify_jobs(jobs: list[dict], min_score: int = 7, max_per_msg: int = 10) -> None:
    """Send a digest of new high-score jobs. jobs = current run's job list."""
    top = [j for j in jobs if j.get("score", 0) >= min_score]
    top.sort(key=lambda j: j.get("score", 0), reverse=True)

    if not top:
        return

    for chunk in _chunks(top, max_per_msg):
        lines = [f"💼 <b>{len(top)} new jobs</b> (score ≥ {min_score})\n"]
        for j in chunk:
            badge = SCORE_BADGE.get(j["score"], "⚪")
            pay   = f" · {j['pay_text']}" if j.get("pay_text") else ""
            lines.append(
                f"{badge} <b>{j['title']}</b> — {j.get('company','')}\n"
                f"   {j['source']}{pay} · score {j['score']}\n"
                f"   <a href=\"{j['url']}\">Apply →</a>"
            )
        _send("\n\n".join(lines))


def notify_events(events: list[dict], days_ahead: int = 7) -> None:
    """Send upcoming events starting within days_ahead days."""
    now = datetime.now(timezone.utc)
    upcoming = []
    for e in events:
        try:
            start = datetime.fromisoformat(e["start_at"].replace("Z", "+00:00"))
            if 0 <= (start - now).days <= days_ahead:
                upcoming.append((start, e))
        except Exception:
            continue

    if not upcoming:
        return

    upcoming.sort(key=lambda x: x[0])
    lines = [f"📅 <b>{len(upcoming)} event{'s' if len(upcoming)>1 else ''} this week</b>\n"]
    for start, e in upcoming:
        date  = f"{start.day} {start.strftime('%b')}"
        cost  = "Free" if e.get("is_free") else "Paid"
        venue = " · " + e["venue"] if e.get("venue") and not e.get("is_online") else " · Online"
        lines.append(
            f"🗓 <b>{e['title']}</b>\n"
            f"   {date}{venue} · {cost}\n"
            f"   <a href=\"{e['url']}\">RSVP →</a>"
        )

    # split if over Telegram's 4096 char limit
    for chunk in _chunks(lines[1:], 5):
        _send(lines[0] + "\n\n" + "\n\n".join(chunk))


def notify_failure(errors: list[tuple]) -> None:
    """Alert when one or more scrapers fail. errors = [(name, msg), ...]"""
    if not errors:
        return
    lines = ["⚠️ <b>Job Hunter scrape errors</b>\n"]
    for name, msg in errors:
        lines.append(f"❌ <code>{name}</code>: {msg[:200]}")
    _send("\n".join(lines))


def notify_weekly_summary(jobs: list[dict], events: list[dict]) -> None:
    """Sunday digest: top 5 jobs + all upcoming events."""
    top5 = sorted(jobs, key=lambda j: j.get("score", 0), reverse=True)[:5]

    lines = ["📊 <b>Weekly Job Hunter Summary</b>\n"]
    lines.append("<b>Top jobs this week:</b>")
    for j in top5:
        badge = SCORE_BADGE.get(j["score"], "⚪")
        pay   = f" · {j['pay_text']}" if j.get("pay_text") else ""
        lines.append(f"{badge} <a href=\"{j['url']}\">{j['title']}</a>{pay} · score {j['score']}")

    _send("\n".join(lines))
    notify_events(events, days_ahead=14)
