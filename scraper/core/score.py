import re
from datetime import datetime, timezone

SOURCE_TIER: dict[str, int] = {
    "himalayas":      2,
    "dataannotation": 2,
    "wwr":            1,
    "problogger":     1,
    "alignerr":       1,
    "mercor":         1,
    "oneforma":       1,
    "aggregator":     0,
    "proz":           0,
}

SCAM_PHRASES = [
    "unlimited earnings", "unlimited income",
    "be your own boss", "pyramid scheme", " mlm ",
    "guaranteed income", "work from home guaranteed",
    "get rich", "financial freedom opportunity",
    "no experience required, earn",
]

VAGUE_PAY = ["competitive", "negotiable", "doe", "tbd"]

# handles: $40/hr, $25-$50/hr, Up to $150+/hr, $1,500
PAY_RE = re.compile(r'\$\s*([\d,]+)\+?', re.IGNORECASE)


def parse_pay(pay_text: str | None) -> int | None:
    if not pay_text:
        return None
    m = PAY_RE.search(pay_text)
    if not m:
        return None
    return int(m.group(1).replace(",", ""))


def _freshness(posted_at: str | None) -> int:
    # shortcut: null posted_at gets no freshness score, revisit if sources add dates
    if not posted_at:
        return 0
    try:
        dt = datetime.fromisoformat(posted_at.replace("Z", "+00:00"))
        hours = (datetime.now(timezone.utc) - dt).total_seconds() / 3600
        if hours < 24:
            return 3
        if hours < 48:
            return 2
        if hours < 168:
            return 1
    except (ValueError, TypeError):
        pass
    return 0


def score(job: dict) -> int:
    text = f"{job.get('title', '')} {job.get('description', '')}".lower()
    tags_text = " ".join(job.get("tags") or []).lower()
    combined = text + " " + tags_text
    points = 0

    points += _freshness(job.get("posted_at"))

    # fall back to pre-computed pay_min (e.g. Himalayas USD-formatted pay_text)
    pay_min = parse_pay(job.get("pay_text")) or job.get("pay_min")
    if pay_min is not None:
        points += 2
        if pay_min > 30:  points += 1
        if pay_min > 80:  points += 1
        if pay_min > 100: points += 1
    elif any(v in combined for v in VAGUE_PAY):
        points -= 1

    points += SOURCE_TIER.get(job.get("source", ""), 0)

    if job.get("company"):
        points += 1

    if "contract" in combined or "freelance" in combined:
        points += 1

    if any(phrase in combined for phrase in SCAM_PHRASES):
        points -= 3

    if not job.get("description") or len(job["description"]) < 50:
        points -= 1

    return max(0, min(10, points))
