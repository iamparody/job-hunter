# Scoring Specification — No LLM

Scores are integers 0–10. Each job starts at 0. Rules add or subtract points.
Final score is clamped to [0, 10].

---

## Positive Signals

| Rule | Points | Implementation |
|---|---|---|
| Posted within 24h | +3 | `(now - posted_at).hours < 24` |
| Posted within 48h | +2 | `< 48h` (replaces 24h tier) |
| Posted within 7 days | +1 | `< 168h` (replaces 48h tier) |
| Pay present in text | +2 | regex: `\$[\d,]+(?:\.\d+)?(?:\s*[-–]\s*\$[\d,]+)?(?:\s*/\s*hr)?` |
| Pay > $30/hr | +1 | parsed from above, bonus stacked |
| Source tier 1 (DataAnnotation, Himalayas) | +2 | hardcoded per scraper |
| Source tier 2 (WWR) | +1 | hardcoded per scraper |
| Source tier 3 (aggregators) | +0 | no bonus |
| Company name present | +1 | field not null/empty |
| "contract" or "freelance" in title/tags | +1 | case-insensitive keyword match |

**Max possible:** 3 + 2 + 1 + 2 + 2 + 1 + 1 = 12 → clamped to 10

---

## Negative Signals (Scam / Low Quality)

| Rule | Points | Trigger phrases |
|---|---|---|
| Scam phrase present | -3 | "unlimited earnings", "unlimited income", "be your own boss", "pyramid", "mlm", "guaranteed income", "work from home guaranteed" |
| Vague pay only | -1 | "competitive", "negotiable", "DOE", "TBD" with no dollar amount |
| No description | -1 | description field empty or < 50 chars |

---

## Pay Extraction Regex

```python
import re

PAY_RE = re.compile(
    r'\$\s*([\d,]+)(?:\.\d+)?'           # $XX or $XX,XXX
    r'(?:\s*[-–]\s*\$\s*([\d,]+))?'      # optional range
    r'(?:\s*/\s*(?:hr|hour|hourly))?',    # optional /hr
    re.IGNORECASE
)
```

Parse the lower bound of range as the canonical pay figure for filtering.

---

## Scam Phrase List

```python
SCAM_PHRASES = [
    "unlimited earnings", "unlimited income",
    "be your own boss", "pyramid scheme", " mlm ",
    "guaranteed income", "work from home guaranteed",
    "get rich", "financial freedom opportunity",
    "no experience required, earn",   # combined signal
]
```

Match case-insensitive against `title + " " + description`.

---

## Notes

- Freshness tiers are mutually exclusive — only highest matching tier applies
- Pay tiers stack (present = +2, AND > $30 = +1 more)
- Score of 7+ = high confidence genuine gig
- Score of 4–6 = worth reviewing
- Score < 4 = show but deprioritize
