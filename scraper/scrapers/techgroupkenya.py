import hashlib, time
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone

BASE = "https://events.techgroupkenya.co.ke"
_HEADERS = {"User-Agent": "Mozilla/5.0"}

TECH_KW = {
    "tech", "data", "ai", "ml", "python", "engineering", "developer", "software",
    "cloud", "devops", "startup", "analytics", "machine learning", "llm", "nlp",
    "kubernetes", "docker", "hackathon", "fintech", "api", "open source", "web3",
    "blockchain", "product", "design", "backend", "frontend", "fullstack",
}

# categories that are relevant — TGK uses these exact strings
RELEVANT_CATS = {
    "artificial intelligence & data",
    "software development",
    "cloud & devops",
    "cybersecurity",
    "startups & entrepreneurship",
    "product & design",
    "fintech",
    "web3 & blockchain",
    "open source",
    "data science",
    "iot & hardware",
}


def _score(ev: dict) -> int:
    text = (ev["title"] + " " + (ev["description"] or "") + " " + ev.get("category", "")).lower()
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


def _parse_date(text: str) -> str | None:
    """'Dec 31, 2026' → ISO date string, or None."""
    text = text.strip()
    for fmt in ("%b %d, %Y", "%B %d, %Y"):
        try:
            return datetime.strptime(text, fmt).replace(
                hour=0, minute=0, second=0, tzinfo=timezone.utc
            ).isoformat()
        except ValueError:
            continue
    return None


def _scrape_page(url: str) -> list[dict]:
    r = requests.get(url, headers=_HEADERS, timeout=10)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "lxml")

    now_dt  = datetime.now(timezone.utc)
    now_iso = now_dt.isoformat()
    results = []

    for card in soup.find_all("a", class_="event-card"):
        href = card.get("href", "")

        # category
        cat_el = card.find(class_="event-category")
        category = cat_el.get_text(strip=True).lower() if cat_el else ""

        # skip non-tech categories entirely
        if category and category not in RELEVANT_CATS:
            continue

        # title
        title_el = card.find(class_="event-title")
        title = title_el.get_text(strip=True) if title_el else ""
        if not title:
            continue

        # meta row: date | location | price
        meta = card.find(class_="event-meta-row")
        spans = meta.find_all("span") if meta else []
        date_text = spans[0].get_text(strip=True) if len(spans) > 0 else ""
        location  = spans[1].get_text(strip=True) if len(spans) > 1 else ""
        is_free   = bool(card.find(class_=lambda c: c and "is-free" in c))

        start_at = _parse_date(date_text)

        # skip past events
        if start_at:
            try:
                if datetime.fromisoformat(start_at) < now_dt:
                    continue
            except Exception:
                pass

        rec = {
            "id":          hashlib.sha256(f"{title}{start_at}{location}".encode()).hexdigest()[:16],
            "title":       title,
            "description": "",
            "url":         href if href.startswith("http") else BASE + href,
            "start_at":    start_at or "",
            "end_at":      "",
            "venue":       location,
            "city":        "Nairobi",
            "is_online":   location.strip().lower() == "online",
            "is_free":     is_free,
            "price":       None,
            "spots_remaining": None,
            "organizer":   "",
            "category":    category,
            "source":      "techgroupkenya",
            "fetched_at":  now_iso,
        }
        rec["score"] = _score(rec)
        results.append(rec)

    return results


def _next_page_url(soup) -> str | None:
    nxt = soup.find("a", class_=lambda c: c and "next" in c)
    if nxt and nxt.get("href"):
        return nxt["href"]
    return None


def scrape() -> list[dict]:
    events: list[dict] = []
    url = f"{BASE}/events/"
    seen: set[str] = set()

    while url:
        try:
            r = requests.get(url, headers=_HEADERS, timeout=10)
            r.raise_for_status()
            soup = BeautifulSoup(r.text, "lxml")

            page_events = _scrape_page(url)
            for ev in page_events:
                if ev["id"] not in seen:
                    seen.add(ev["id"])
                    events.append(ev)

            url = _next_page_url(soup)
            if url:
                time.sleep(1)
        except Exception as e:
            print(f"[techgroupkenya] {url}: {e}")
            break

    return events


if __name__ == "__main__":
    evs = scrape()
    print(f"[techgroupkenya] {len(evs)} upcoming tech events")
    for e in evs:
        free = "Free" if e["is_free"] else "Paid"
        print(f"  {e['start_at'][:10]} | {free:4} | {e['category'][:30]:<30} | {e['title'][:55]}")
