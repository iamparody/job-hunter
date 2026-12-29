# CLAUDE.md — Job Hunter Governance

## Project

**job-hunter**: A web application that scrapes niche remote/AI-training/freelance job boards on a schedule, deduplicates and scores listings by authenticity + pay, and serves them as a filterable dashboard. No LLM. No paid APIs for MVP.

## Folder Map

```
Applicant/
├── CLAUDE.md                    ← you are here (governance + conventions)
├── progress.md                  ← task tracking (source of truth for what's done)
├── docs/
│   ├── research/
│   │   ├── sources.md           ← per-source API limits, URLs, auth requirements
│   │   └── scoring-spec.md      ← scoring algorithm rules (no LLM)
│   └── architecture.md          ← system design decisions
├── scraper/                     ← Python scraper (runs on schedule, writes to Supabase)
│   ├── scrapers/                ← one file per source
│   │   ├── himalayas.py
│   │   ├── weworkremotely.py
│   │   ├── dataannotation.py
│   │   └── aggregators.py
│   ├── core/
│   │   ├── score.py             ← scoring rules
│   │   └── db.py                ← SQLite init, upsert, fetch (swap to Supabase later)
│   ├── main.py                  ← run this to scrape + push
│   └── requirements.txt
└── web/                         ← Astro frontend (reads from Supabase, deploys to Vercel)
    ├── src/
    │   ├── pages/
    │   │   └── index.astro      ← job listings dashboard
    │   ├── components/
    │   │   ├── JobCard.astro
    │   │   ├── FilterSidebar.astro
    │   │   └── Nav.astro
    │   ├── lib/
    │   │   └── supabase.ts      ← Supabase client
    │   └── styles/
    │       └── global.css
    ├── astro.config.mjs
    └── package.json
```

## Tech Stack

### Scraper (Python)
| Layer | Choice | Why |
|---|---|---|
| Language | Python 3.11+ | best scraping ecosystem |
| HTTP | `requests` | simple, no overhead |
| RSS | `feedparser` | handles malformed feeds (WWR quirks) |
| HTML parsing | `beautifulsoup4` + `lxml` | DataAnnotation plain HTML |
| DB | `sqlite3` (stdlib) | zero setup, local, swap to Supabase post-MVP |
| Scheduling | Windows Task Scheduler | no daemon needed for MVP |

### Frontend (Astro)
| Layer | Choice | Why |
|---|---|---|
| Framework | Astro 4+ | SSR + islands, same stack proven in peerpal-blog |
| Interactivity | Vanilla JS (no React needed for MVP) | filter/sort is simple DOM manipulation |
| Data source | SQLite (MVP) → Supabase (production) | local first, no account needed |
| Deployment | Local dev server (MVP) → Vercel (production) | ship working app first |
| Styling | CSS custom properties | same pattern as peerpal-blog |
| Firecrawl | NOT in MVP | all current targets are plain HTML/RSS/JSON |
| LLM | NOT in MVP | regex + heuristics cover 80% |

## Sources

### Confirmed MVP

| Source | Category | Method | Auth | Rate Limit |
|---|---|---|---|---|
| Himalayas.app | Remote tech/contracts | JSON API | Free key (email signup) | 60 req/min, 10k/day |
| We Work Remotely | General remote | RSS (12 feeds) | None | Unlimited |
| DataAnnotation.tech | AI training | HTML scrape | None | 1 req/5s (polite) |
| aitraining.jobs | AI training (Outlier proxy) | Firecrawl | Firecrawl API key | 1 credit/scrape |
| ProBlogger | Writing & content | Firecrawl | Firecrawl API key | 1 credit/scrape |
| Mercor | AI training/contracts | Firecrawl | Firecrawl API key | 1 credit/scrape |
| Alignerr | AI training | HTML scrape | None | 1 req/5s (polite) |
| OneForma | Translation/AI tasks | Firecrawl | Firecrawl API key | 1 credit/scrape |

### Optional

| Source | Category | Method | Auth | Notes |
|---|---|---|---|---|
| ProZ.com | Translation | RSS (personal token) | Free account required | Set `PROZ_RSS_URL` in `.env` — scraper skips if absent |

### Static Resource Links (UI only — not scraped)

| Source | Category | Pay | Notes |
|---|---|---|---|
| Playlist Push | Music curation | Up to $15/review | Application-based, legit, no public listings |
| Slicethepie | Music/fashion review | $0.02–$0.20/review | Legit since 2007, very low pay |
| cash4minutes.com | Listen & earn | Unknown per-call | Unverified, include as link only |

### Dropped

| Source | Reason |
|---|---|
| micro1 | JS-rendered, no job data visible even with Firecrawl |
| radioearn.com | Red flags: incomplete company info, no independent reviews |
| Outlier.ai direct | 403 — login required |
| CrowdGen / Appen | No public job board |
| Reddit | API closing Jan–Mar 2027 |
| LinkedIn / Upwork / Fiverr | Auth walls / bot detection |
| tasklanding.ai | Domain dead |
| suremedia.agency | $5/month paywall |
| glootraining | Does not exist |
| Contra | Job board too thin |
| Respondent.io | Login required |

## Conventions

### Scraper
- Each scraper returns `list[dict]` matching the Job schema (see `docs/architecture.md`)
- Dedup key: `sha256(title + company + source)` — stored as `id` in Supabase
- All datetimes stored as UTC ISO-8601 strings
- Scores are integers 0–10; never floats
- No scraper makes more than 1 request per 2 seconds to any host
- Never commit `.env` files

### Frontend
- Supabase queries happen server-side in Astro (`.astro` files, not client JS)
- Client JS only for filter/sort interactions (no framework needed)
- Filtering via URL query params (`?source=himalayas&min_score=6`)
- Never expose Supabase service key in client-side code — use anon key only

## Database

**MVP:** SQLite — `data/jobs.db` auto-created on first scraper run. No setup needed.
**Production:** Migrate to Supabase. Schema is identical — swap the client, same queries.

## MVP Definition (80%)

Working app that:
1. Python scraper fetches from all 4 confirmed sources and upserts to Supabase
2. Deduplicates across runs via hash id
3. Scores each job (0–10) by freshness + pay + source trust + scam-phrase penalty
4. Astro page at `/` reads jobs from Supabase and renders filterable dashboard
5. Deployed to Vercel — live URL

## Out of Scope for MVP

- Proxy rotation
- Auth-walled sources (Outlier direct, LinkedIn, Upwork)
- Email/push notifications
- User accounts / saved jobs
- LLM-based scoring
- Mobile app
