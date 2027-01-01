import os

import requests
from dotenv import load_dotenv

load_dotenv()


def scrape(url: str) -> str:
    key = os.getenv("FIRECRAWL_API_KEY")
    if not key:
        raise EnvironmentError("FIRECRAWL_API_KEY not set in .env")
    r = requests.post(
        "https://api.firecrawl.dev/v2/scrape",
        json={"url": url, "formats": ["markdown"]},
        headers={"Authorization": f"Bearer {key}"},
        timeout=60,
    )
    r.raise_for_status()
    return r.json().get("data", {}).get("markdown") or ""
