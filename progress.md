# progress.md — Job Hunter Task Tracking

## Status Legend
`[ ]` todo · `[~]` in progress · `[x]` done · `[-]` dropped

---

## Phase 0 — Research & Planning
- [x] Identify target sources (LinkedIn/Upwork/Fiverr confirmed dead ends)
- [x] Confirm Himalayas free JSON API — no auth, 60 req/min, filters available
- [x] Confirm WWR RSS — 12 category feeds, ~457 jobs, no auth
- [x] Confirm DataAnnotation — plain HTML, server-rendered, no JS needed
- [x] Test Outlier direct — 403, login required → use aitraining.jobs aggregator
- [x] Test aitraining.jobs — JS-rendered (Next.js), needs Firecrawl not plain HTTP
- [x] Confirm CrowdGen/Appen — no public job board, dropped
- [x] Confirm Reddit API — closing Jan 2027, dropped
- [x] Confirm ProBlogger — server-rendered HTML + RSS feed, no auth, writing/content niche
- [x] Confirm ProZ.com — personalised RSS only, free account required, added as optional
- [x] Assess tasklanding.ai — dead (ECONNREFUSED), dropped
- [x] Assess suremedia.agency — $5/month paywall, dropped
- [x] Assess glootraining — does not exist, dropped
- [x] Assess Contra — job board too thin, dropped
- [x] Assess Respondent.io — login required, dropped
- [x] Expand scope: all remote freelance/contract categories (not just AI training)
- [x] Confirm Mercor — public JSON API, 342 jobs, no auth
- [x] Confirm Alignerr — server-rendered HTML, 44 roles, pay shown, no auth
- [x] Confirm OneForma — server-rendered HTML, remote projects public, no auth
- [x] Assess micro1 — JS-rendered, no data visible, dropped
- [x] Assess radioearn.com — red flags, dropped
- [x] Categorise Playlist Push / Slicethepie / cash4minutes — static UI links, not scraped
- [x] Identify WWR RSS 4 parsing traps — documented in sources.md
- [x] Identify better-sqlite3 Windows node-gyp trap → decision: Astro reads JSON, not SQLite
- [x] Identify null posted_at risk (DataAnnotation) → fallback to fetched_at, zero freshness bonus
- [x] Identify pay regex edge cases ("Up to $150+/hr") → strip `+`, take first match
- [x] Confirm app type: Astro + SQLite (MVP) → Supabase (production)
- [x] Confirm data bridge: scraper writes jobs.db + exports jobs.json → Astro reads JSON
- [x] Confirm Astro mode: SSG + dev server hot-reload for MVP
- [x] Document all findings in `docs/research/sources.md`
- [x] Write CLAUDE.md governance
- [x] Write scoring spec in `docs/research/scoring-spec.md`
- [x] Write architecture doc in `docs/architecture.md`
- [x] Define folder structure
- [x] Pre-build failure point assessment — all unknowns resolved

---

## Phase 1 — Project Scaffold
- [x] Create folder structure (`scraper/`, `scraper/scrapers/`, `scraper/core/`, `web/`, `data/`)
- [x] Write `scraper/requirements.txt`
- [x] Write `scraper/core/db.py` — SQLite init, upsert, JSON export
- [x] Write `scraper/core/score.py` — scoring rules (pure functions, no I/O)

---

## Phase 2 — Scrapers (build in this order, test each independently)
- [x] `scraper/scrapers/himalayas.py` — JSON API, cursor pagination → 60 jobs, scores 6–7
  - note: pubDate is Unix timestamp (int) — converted to ISO in _to_iso()
- [x] `scraper/scrapers/weworkremotely.py` — 11 RSS feeds, 4 traps handled → 99 jobs, scores 2–6
- [x] `scraper/scrapers/dataannotation.py` — HTML scrape → 157 jobs, scores 7–7
- [x] `scraper/scrapers/problogger.py` — Firecrawl (RSS 404, HTML WP structure) → 6 jobs, scores 2–3
- [x] `scraper/scrapers/mercor.py` — Firecrawl + markdown regex (403 on plain HTTP) → 16 jobs, scores 1–5
- [x] `scraper/scrapers/alignerr.py` — plain HTML → 44 jobs, scores 5–5
- [x] `scraper/scrapers/oneforma.py` — Firecrawl + markdown regex → 5 jobs, scores 2–2
- [x] `scraper/scrapers/aggregators.py` — Firecrawl for aitraining.jobs → 8 jobs, scores 2–4
- [x] `scraper/scrapers/proz.py` — optional RSS, skips silently if PROZ_RSS_URL absent
- [x] `scraper/core/fc.py` — shared Firecrawl helper (v2 API, suppresses deprecation warning)

---

## Phase 3 — Orchestrator + Frontend
- [x] `scraper/main.py` — all 9 scrapers, scores, upserts, exports JSON — 531 jobs in 85s
- [x] Astro project init in `web/` — minimal template, static mode
- [x] `web/src/pages/index.astro` — reads jobs.json, renders all cards, URL-sync filters
- [x] `web/src/components/JobCard.astro` — score ring, pay badge, tags, relative date
- [x] `web/src/components/FilterSidebar.astro` — keyword, min score, min pay, source, sort
- [x] `web/src/styles/global.css` — dark theme, design tokens, responsive
- [x] Client JS: filter/sort/hide cards, URL query param sync, reset button
- [x] Build passes clean — 1 page, 886ms, no errors

---

## Phase 4 — Polish (MVP completion)
- [x] Pagination — 25 per page, Prev/Next controls, URL sync (?page=N)
- [x] Post recency filter — last 24h / 7d / 30d select in sidebar
- [x] Skills/tags filter — top 15 tags by frequency, scrollable checkboxes
- [x] Country/location filter — from Himalayas locationRestrictions, "Worldwide" for null
- [x] Rate limit protection — `--fast` flag skips Firecrawl sources, warns if < 4h since last run
- [x] Per-source last-run tracking — `data/last_run.json` written after each run
- [x] Date sort fix — data-posted attribute now carries Unix seconds (was missing before)
- [x] Location display on job cards — blue tag for location-restricted roles
- [x] DB schema migration — added `location TEXT` column, safe on existing DBs
- [x] DataAnnotation fix — garbled titles/pay fixed with correct CSS selectors
- [ ] Re-run `python -m scraper.main` to populate location data and clean DataAnnotation rows
- [ ] Scam phrase wordlist tuning against real scraped data
- [ ] Source trust tier calibration (check score distribution across sources)
- [ ] `.env.example` file
- [ ] README — setup steps, prerequisite keys, how to run scraper + dev server
- [ ] Windows Task Scheduler setup guide for auto-scrape

---

## Prerequisites (must be done before first run)
- [ ] Sign up for Himalayas free API key → himalayas.app/api → save as `HIMALAYAS_API_KEY`
- [ ] Sign up for Firecrawl free key → firecrawl.dev → save as `FIRECRAWL_API_KEY`
- [ ] (Optional) Sign up at proz.com → Jobs page → orange RSS button → save URL as `PROZ_RSS_URL`

---

## Phase 5 — Deployment & Automation
- [x] GitHub repo — https://github.com/iamparody/job-hunter
- [x] README with badges, setup table, source list, env var reference
- [x] `.gitignore` — excludes `.env`, `jobs.db`, `jobs.json`, `.claude/`, CV
- [x] `jobs.json` committed — Vercel reads it at build time
- [x] GitHub Actions daily scrape workflow (`.github/workflows/scrape.yml`)
  - runs 06:00 UTC daily, `--weekly` on Sundays
  - source count check warns on zero-job sources
  - commits and pushes `jobs.json` on change → triggers Vercel redeploy
- [x] Vercel deployment — web/ as root directory, Astro auto-detected
- [ ] Add `FIRECRAWL_API_KEY` to GitHub Secrets
- [ ] Add `HIMALAYAS_API_KEY` to GitHub Secrets once registered
- [ ] Verify first Actions run completes cleanly

---

## Phase 6 — Meetup Finder
Sources: Luma + Tech Group Kenya (aggregates Eventbrite+Luma+organizer pages). LinkedIn/Meetup.com dropped.

- [x] `scraper/scrapers/luma.py` — `__NEXT_DATA__` scrape, no auth needed, 4 Nairobi events
- [x] `scraper/scrapers/techgroupkenya.py` — plain HTML, `<a class="event-card">`, 7 tech events, RELEVANT_CATS filter
- [x] `scraper/core/db.py` — `events` table added; dedup key `sha256(title+start_at+venue)`
- [x] Relevance scoring for events (0–10) — keyword match, is_free, is_online, days_until
- [x] Export `data/events.json` from in-memory run (expired events auto-drop on export)
- [x] Jobs also export from in-memory run — removed listings drop off after next scrape
- [x] `web/src/pages/meetups.astro` — date-sorted cards, keyword/score/recency/type/cost/source filters
- [x] Nav updated across all pages: Jobs · Companies · Projects · Meetups
- [-] Eventbrite API — 504 on signup day, revisit when back up; TGK already aggregates it
- [-] `EVENTBRITE_API_KEY` — skipped, TGK covers Eventbrite listings

---

## Phase 7 — Telegram Notifications

- [x] Bot created — @JobHuntParodyBot
- [x] `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` saved to `.env` and GitHub Secrets
- [x] `scraper/core/notify.py` — jobs digest (score ≥ 7) + events digest (within 7 days) + Sunday weekly summary
  - time-window approach (26h lookback) — no persistent state needed, works on fresh Actions DB
  - splits at 10 items per message to stay under Telegram 4096 char limit
  - never raises — logs error and continues
- [x] Wired into `scraper/main.py` — runs after export; Sunday triggers weekly summary
- [x] GitHub Actions workflow updated — `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` passed as env vars
- [x] `data/events.json` committed alongside `jobs.json` on each Actions run

---

## Phase 8 — PWA + Browser Push Notifications
Two separate features. PWA is easy. Browser push requires a backend.

### PWA (installable app) — no backend needed
- [x] `@vite-pwa/astro` installed and wired into `astro.config.mjs`
- [x] Manifest — name, short_name, icons, theme_color `#0F172A`, display: standalone
- [x] Icons generated — 192px and 512px (`web/public/icons/`)
- [x] Service worker — network-first for pages/data, cache-first for static assets; 13 entries precached
- [x] `Nav.astro` component — shared across all 4 pages, eliminates nav duplication
- [x] Install button — visible by default in header; hides if running standalone
  - Android Chrome: fires native install prompt
  - iOS Safari: shows "Share → Add to Home Screen" instructions (no native API available)
- [x] Responsive header — nav scrolls horizontally on mobile <600px, no overflow

### Browser Push Notifications — requires Supabase migration first
- [ ] Migrate jobs/events DB to Supabase (prerequisite — enables persistent subscription storage)
- [ ] Vercel Serverless Function: `POST /api/subscribe` — stores push subscription in Supabase
- [ ] Vercel Serverless Function: `POST /api/notify` — reads subscriptions, sends web-push
  - VAPID keys generated once, stored as Vercel env vars
  - failure point: expired subscriptions return 410 Gone → delete from Supabase, don't retry
- [ ] GitHub Actions webhook step: after scrape, POST to `/api/notify` to trigger push sends
- [ ] Service worker push handler: show notification with title, score, link on receive
- [ ] Permission prompt in UI: shown after user has visited 3+ times (not on first load)

---

## Phase 9 — Projects Page: Task Steps
Add real, actionable task breakdowns to each project card on the Projects page.

- [ ] Define task-step schema in `data/projects.json` — e.g. `steps: [{label, status, notes}]`
- [ ] Render steps as a checklist inside each project card (`proj-card`)
- [ ] Style: collapsible or inline list, consistent with existing card layout

---

## Dropped / Out of Scope
- [-] Outlier direct scrape (403, auth wall)
- [-] CrowdGen/Appen (no public board)
- [-] Reddit (API closing Jan 2027)
- [-] LinkedIn / Upwork / Fiverr (auth walls)
- [-] tasklanding.ai (domain dead)
- [-] suremedia.agency ($5/month paywall)
- [-] glootraining (does not exist)
- [-] Contra (job board too thin)
- [-] Respondent.io (login required)
- [-] better-sqlite3 in Astro (node-gyp Windows issues → use JSON export instead)
- [-] Jinja2 HTML output (replaced by Astro frontend)
- [-] Proxy rotation (no current source needs it)
- [-] Notifications (post-MVP)
- [-] User accounts / saved jobs (post-MVP)
- [-] LLM scoring (post-MVP)
- [-] Supabase (post-MVP — swap in after MVP works)

---

## Notes
- Last updated: 2026-12-29
- Data bridge decision: Python owns SQLite, Astro owns JSON. No native modules in frontend.
- aitraining.jobs confirmed JS-rendered — Firecrawl required (free tier: 1000 credits/month, ~180 used at 4h interval)
- WWR `state` field = employer HQ, not job location — ignore it
- Pay regex: `r'\$\s*([\d,]+)\+?'` — take first match as pay_min
- Freshness scoring: null posted_at → no bonus, no penalty, no crash
