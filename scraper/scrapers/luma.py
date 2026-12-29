import hashlib, json, re, time
import requests
from datetime import datetime, timezone

# discovery pages — add community calendar slugs here as found
PAGES = [
    "https://lu.ma/nairobi",
]

TECH_KW = {
    "tech", "data", "ai", "ml", "python", "engineering", "developer", "software",
    "cloud", "devops", "startup", "analytics", "machine learning", "llm", "nlp",
    "kubernetes", "docker", "hackathon", "fintech", "api", "open source", "web3",
    "blockchain", "product", "design", "backend", "frontend", "fullstack",
}

_HEADERS = {"User-Agent": "Mozilla/5.0"}


def _score(ev: dict) -> int:
    text = (ev["title"] + " " + (ev["description"] or "")).lower()
    pts = min(sum(1 for kw in TECH_KW if kw in text) * 2, 6)
    if ev["is_free"]:
        pts += 2
    if ev["is_online"]:
        pts += 1
    try:
        start = datetime.fromisoformat(ev["start_at"].replace("Z", "+00:00"))
        days = (start - datetime.now(timezone.utc)).days
        pts += 2 if days <= 7 else (1 if days <= 30 else 0)
    except Exception:
        pass
    return min(pts, 10)


def _parse(url: str) -> list[dict]:
    r = requests.get(url, headers=_HEADERS, timeout=10)
    r.raise_for_status()

    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', r.text, re.S)
    if not m:
        return []

    raw_events = (
        json.loads(m.group(1))
        .get("props", {}).get("pageProps", {})
        .get("initialData", {}).get("data", {})
        .get("events", [])
    )

    now_iso = datetime.now(timezone.utc).isoformat()
    now_dt  = datetime.now(timezone.utc)
    results = []

    for item in raw_events:
        ev      = item.get("event", {})
        start   = ev.get("start_at", "")

        try:
            if datetime.fromisoformat(start.replace("Z", "+00:00")) < now_dt:
                continue
        except Exception:
            continue

        slug    = ev.get("url", "")
        geo     = ev.get("geo_address_info", {})
        ticket  = item.get("ticket_info", {})
        hosts   = item.get("hosts", [])

        rec = {
            "id":               hashlib.sha256(
                                    f"{ev.get('name','')}{start}{geo.get('full_address','')}".encode()
                                ).hexdigest()[:16],
            "title":            ev.get("name", ""),
            "description":      "",  # not available on discovery listing
            "url":              f"https://lu.ma/{slug}" if slug else "",
            "start_at":         start,
            "end_at":           ev.get("end_at", ""),
            "venue":            geo.get("full_address", "") or geo.get("short_address", ""),
            "city":             geo.get("city", ""),
            "is_online":        ev.get("location_type") == "virtual",
            "is_free":          ticket.get("is_free", True),
            "price":            ticket.get("price"),
            "spots_remaining":  ticket.get("spots_remaining"),
            "organizer":        hosts[0].get("name", "") if hosts else "",
            "category":         "",
            "source":           "luma",
            "fetched_at":       now_iso,
        }
        rec["score"] = _score(rec)
        results.append(rec)

    return results


def scrape() -> list[dict]:
    events = []
    for url in PAGES:
        try:
            events.extend(_parse(url))
        except Exception as e:
            print(f"[luma] {url}: {e}")
        time.sleep(1)
    return events


if __name__ == "__main__":
    evs = scrape()
    print(f"[luma] {len(evs)} upcoming events")
    for e in evs:
        print(f"  score={e['score']} free={e['is_free']} | {e['title']} | {e['start_at'][:10]} | {e['venue'][:40]}")
