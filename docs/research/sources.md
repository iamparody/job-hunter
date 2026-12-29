# Source Research — API Limits & Requirements

_Researched: 2026-12-29 via browser search_

---

## Himalayas.app — JSON API

**Status:** MVP YES

| Item | Detail |
|---|---|
| Base URL | `https://himalayas.app/jobs/api` |
| Search URL | `https://himalayas.app/jobs/api/search` |
| Auth | No key needed; free key (email signup) for higher limits |
| Rate limit (keyed) | 60 req/min · 10,000 req/UTC day |
| Rate limit (unkeyed) | Shared public pool — lower, unspecified |
| Pagination | `limit` 1–20 (default 20), cursor-based |
| Response cache | Browse: 2h · Search: 4h · Single job: 10m |
| Useful filters | `employment_type=contract`, `ai_training=hide` (invert to show only), `sort=recent`, `q=keyword` |
| RSS alt | `https://himalayas.app/jobs/rss` — 100 newest jobs |

**Setup needed:** Email signup at himalayas.app/api for free key. Store key in `.env` as `HIMALAYAS_API_KEY`.

---

## We Work Remotely — RSS

**Status:** MVP YES

| Item | Detail |
|---|---|
| All jobs feed | `https://weworkremotely.com/remote-jobs.rss` |
| Category feeds | `/remote-jobs/categories/{slug}.rss` |
| Auth | None |
| Rate limit | None stated; be polite (1 req/5s) |
| Feed size | ~92 jobs newest feed · ~457 total across 12 feeds |
| Parser | Use `feedparser` — do NOT parse raw XML |

**Category slugs:** `customer-support`, `design`, `full-stack-programming`, `front-end-programming`, `back-end-programming`, `devops-sysadmin`, `management-and-finance`, `product`, `sales-and-marketing`, `all-other-remote`

**4 confirmed parsing traps (must handle in scraper):**

| Trap | Detail | Fix |
|---|---|---|
| Title format | `"Company: Job Title"` — job titles can also contain colons | `title.split(": ", 1)` — split on first only |
| Country field | Flag emojis + `"and"` as separator — breaks on "Bosnia and Herzegovina" | Split on emoji boundary, not word boundaries |
| `state` field | Employer HQ address, not job location | Ignore entirely — do not use for location filtering |
| Description entities | HTML-entity-encoded (`&amp;`, `&#8211;` etc.) | `feedparser` auto-decodes — don't re-parse raw XML |

**No signup needed.**

---

## DataAnnotation.tech — HTML Scrape

**Status:** MVP YES

| Item | Detail |
|---|---|
| Job board URL | `https://www.dataannotation.tech/job-board-landings/list` |
| Rendering | Server-rendered HTML — no JS needed |
| Auth | None |
| Listings | 157 roles, organized by category |
| Pay | Shown per role: "Up to $X/hr" |
| URL pattern | `/job-board/{role-slug}` for detail pages |
| Rate limit | None stated; use 1 req/5s to be safe |
| posted_at | Not published on list page — will be null |

**posted_at null handling:** Fallback to `fetched_at` for storage. Apply zero freshness bonus in scoring — no crash, no false reward.

**No signup needed.**

---

## aitraining.jobs — Firecrawl Scrape (Outlier proxy)

**Status:** MVP YES — requires Firecrawl (JS-rendered)

| Item | Detail |
|---|---|
| Outlier listings URL | `https://aitraining.jobs/platforms/outlier-scale-ai` |
| Auth | Firecrawl API key only — page itself is public |
| Known listing count | ~19–22 open roles as of Dec 2026 |
| Rendering | JS-rendered (Next.js) — confirmed 403/empty with plain HTTP |
| Update cadence | Page shows "Updated 29 Dec 2026, 12:06 UTC" — hourly updates |
| Redirect URLs | Job links use `/go/[uuid]` affiliate redirects |
| Pay format | "up to $X/hr" or ranges — standard pay regex handles it |

**Firecrawl cost:** 1 credit per scrape. At 4h interval = ~180 credits/month. Free tier = 1,000/month. Well within limits.

**Risk:** Aggregator lags real Outlier listings by unknown hours. Acceptable for MVP.

**Setup needed:** `FIRECRAWL_API_KEY` in `.env`. Free signup at firecrawl.dev.

---

## Mercor — Firecrawl Scrape

**Status:** MVP YES — requires Firecrawl (403 on plain HTTP)

| Item | Detail |
|---|---|
| Board URL | `https://work.mercor.com/explore` |
| Rendering | JS-rendered — 403 on plain HTTP, Firecrawl required |
| Auth | None to browse |
| Listings | 16 live listings confirmed Dec 2026 (all captured) |
| Pay format | `$X - $Y / hour` or `$X / task` — in markdown link body |
| URL pattern | `/explore?listingId=list_XXXX` |
| Rate limit | 1 Firecrawl credit per scrape |

**Note:** Earlier research suggested ~342 jobs via a third-party scraper — actual live board shows 16. Board may be curated/small by design.

**Setup needed:** `FIRECRAWL_API_KEY` in `.env`.

---

## Alignerr — HTML Scrape

**Status:** MVP YES — plain HTTP works

| Item | Detail |
|---|---|
| Job board URL | `https://alignerr.com/jobs` |
| Rendering | Server-rendered HTML — no Firecrawl needed |
| Auth | None to browse; login required to apply |
| Listings | 44 open roles confirmed Dec 2026 (all captured) |
| Pay | Shown per listing (e.g., "$90–120/hr") |
| URL pattern | `/jobs/[UUID]` |
| Categories | Software, engineering, science, medicine, law, finance |
| Rate limit | None stated; 1 req/5s (polite) |

**No signup needed.**

---

## OneForma — Firecrawl Scrape

**Status:** MVP YES — requires Firecrawl (HTML selector mismatch on plain requests)

| Item | Detail |
|---|---|
| Remote projects URL | `https://www.oneforma.com/projects/country/remote/` |
| Rendering | Server-rendered HTML but `<article>` selectors don't match — Firecrawl markdown is cleaner |
| Auth | None to browse |
| Listings | 5 live remote projects confirmed Dec 2026 (all captured) |
| Pay | Not shown in listings — "paid per hour" mentioned in descriptions only |
| URL pattern | `/projects/[project-slug]/` |
| Categories | Translation, AI training, data collection |
| Rate limit | 1 Firecrawl credit per scrape |

**Note:** Only 5 remote projects live at any time — board is small and project-based, not job-listing style.

**Setup needed:** `FIRECRAWL_API_KEY` in `.env`.

---

## Static Resource Links (UI only — not scraped)

| Source | Category | Pay | Why not scraped |
|---|---|---|---|
| playlistpush.com | Music curation | Up to $15/review | Application-based, no public listings |
| slicethepie.com | Music/fashion review | $0.02–$0.20/review | Legit since 2007, tasks only visible after signup |
| cash4minutes.com | Listen & earn | Unknown | Unverified, no public task listings |

---

## ProBlogger — Firecrawl Scrape

**Status:** MVP YES — requires Firecrawl (RSS dead, HTML selectors wrong)

| Item | Detail |
|---|---|
| Board URL | `https://problogger.com/jobs/` |
| Rendering | WP Job Manager — HTML selectors unreliable; Firecrawl markdown is clean |
| RSS | `feeds.feedblitz.com/Problogger/Jobs` → 404. `problogger.com/jobs/feed/` → valid but empty |
| Auth | None |
| Pay | Not shown in listings |
| Category | Writing & content (blog posts, copywriting, SEO, editorial) |
| URL pattern | `problogger.com/jobs/job/[job-slug]/` |
| Rate limit | 1 Firecrawl credit per scrape |

**Setup needed:** `FIRECRAWL_API_KEY` in `.env`.

---

## ProZ.com — RSS (Optional / Translation)

**Status:** OPTIONAL — requires free account + personal RSS token

| Item | Detail |
|---|---|
| Feed type | Personalised RSS — tied to your account entity_id + token |
| Auth | Free account required to generate feed URL |
| Feed URL format | `https://www.proz.com/rss/jobs?entity_id=XXXXX&token=XXXXXXXX` |
| Update cadence | Every 5 minutes |
| Coverage | Translation, interpreting, proofreading — all language pairs |
| Pay | Shown per listing (rate or budget) |
| Login to quote | Required — RSS shows summary only, full details need login |
| Known issue | ProZ blocks some RSS reader servers — direct fetch should work |

**Setup:** Sign up free at proz.com → Jobs page → click orange RSS button → copy personal feed URL → store in `.env` as `PROZ_RSS_URL`.

**Enabled by:** `PROZ_RSS_URL` present in `.env`. Scraper skips this source silently if key is absent.

---

## Dropped Sources

| Source | Reason |
|---|---|
| tasklanding.ai | Domain not resolving — site dead |
| suremedia.agency | $5/month paywall — full listings not publicly accessible |
| Contra | Job board confirmed thin (hundreds of listings across all fields) |
| Respondent.io | Login required to view study listings — no public board |
| glootraining | Does not exist — unrelated company found at that name |
| micro1 | JS-rendered, no job data visible even with Firecrawl |
| radioearn.com | Red flags: incomplete company info ("Kommt noch"), no independent reviews |
| Outlier.ai direct | 403 Forbidden — login required |
| CrowdGen / Appen | No public job board; profile + verification required |
| Reddit | API closing Jan–Mar 2027; new OAuth apps blocked Oct 2026 |
| LinkedIn | Auth wall + bot detection |
| Upwork | Auth wall + reduced AI gigs since 2024 |
| Fiverr | Bot detection |

| Source | Reason |
|---|---|
| Outlier.ai direct | 403 Forbidden — login required |
| CrowdGen / Appen | No public job board; profile + verification required |
| Reddit | API closing Jan–Mar 2027; new OAuth apps blocked Oct 2026 |
| LinkedIn | Auth wall + bot detection |
| Upwork | Auth wall + reduced AI gigs since 2024 |
| Fiverr | Bot detection |
