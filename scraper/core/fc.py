import os
import warnings

from dotenv import load_dotenv
from firecrawl import FirecrawlApp

load_dotenv()

# suppress v1-style deprecation warnings from the SDK
warnings.filterwarnings("ignore", category=DeprecationWarning, module="firecrawl")


def scrape(url: str) -> str:
    key = os.getenv("FIRECRAWL_API_KEY")
    if not key:
        raise EnvironmentError("FIRECRAWL_API_KEY not set in .env")
    app = FirecrawlApp(api_key=key)
    result = app.scrape_url(url, params={"formats": ["markdown"]})
    return result.get("markdown") or ""
