# Job Hunter

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat&logo=python&logoColor=white)
![Astro](https://img.shields.io/badge/Astro-4+-FF5D01?style=flat&logo=astro&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-stdlib-003B57?style=flat&logo=sqlite&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green?style=flat)

Scrapes niche remote, AI-training, and freelance job boards on a schedule. Deduplicates, scores, and serves them as a filterable dashboard.

No LLM. No paid APIs for the core pipeline.

---

## Pages

| Route | What it does |
|---|---|
| `/` | Job listings — filter by source, score, pay, recency, location, skills |
| `/companies` | Kenya tech radar — fit scores, skill demand, hiring frequency |
| `/projects` | Portfolio — production data & AI engineering projects |

## Sources

Himalayas · We Work Remotely · DataAnnotation · Alignerr · Mercor · OneForma · ProBlogger · ProZ (optional)

## Scoring

Each job scored 0–10 based on freshness, pay tier, source trust, and scam-phrase penalty. No floats.

## Stack

**Scraper** — Python, requests, feedparser, BeautifulSoup4, firecrawl-py, SQLite  
**Frontend** — Astro 4, vanilla JS, CSS custom properties

---

## Setup

### Scraper

```bash
cd scraper
pip install -r requirements.txt
cp ../.env.example ../.env   # add API keys
python -m scraper.main       # scrape all sources
python -m scraper.main --fast    # skip Firecrawl sources
python -m scraper.main --weekly  # include low-yield sources
```

### Frontend

```bash
cd web
npm install
npm run dev      # localhost:4321
npm run build
```

### Environment variables

```
HIMALAYAS_API_KEY=
FIRECRAWL_API_KEY=
PROZ_RSS_URL=       # optional
```

## Data files

| File | Purpose |
|---|---|
| `data/jobs.db` | SQLite — scraper writes here (gitignored) |
| `data/jobs.json` | Bridge to Astro — regenerated each run (gitignored) |
| `data/companies.json` | Static — Kenya company intelligence |
| `data/projects.json` | Static — portfolio project definitions |
