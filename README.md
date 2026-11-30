# first-customer-finder

Find a new business's likely **first customers** from Google Maps data.
It reads the CSV/JSON produced by
[google-maps-scraper](../google-maps-scraper) and ranks each business
0–100 as a first-customer opportunity.

Pure Python, standard library only — no browser, no API keys, no cost.
This is your own lead-research tool: free, no API keys, no subscriptions.

## What "first customer" means here

A real local business that is easy to find on Google Maps but has a **thin
online presence**: no website, few reviews, no phone or hours listed.
Those businesses are the most likely to pay for a first SEO / website /
Google Business Profile job — the gap is obvious and the fix is cheap.

## Scoring (max 100)

| Rule | Points | Reason code |
|---|---|---|
| No website listed | +40 | `NO_WEBSITE` |
| No phone listed | +15 | `NO_PHONE` |
| Fewer than 10 reviews | +25 | `FEW_REVIEWS` |
| Rating below 4.0 | +10 | `LOW_RATING` |
| No opening hours listed | +5 | `NO_HOURS` |
| Category in the high-need set | +5 | `HIGH_NEED_CATEGORY` |

The high-need set covers categories that usually need local-SEO help
first: dentists, clinics, restaurants, cafes, salons, plumbers,
electricians, lawyers, gyms, bakeries, pharmacies, and ~30 more
(see `HIGH_NEED_KEYWORDS` in `finder/scoring.py`). Matching is a
case-insensitive substring match, so "Dental clinic" matches "dental".

Rules:

- Every point awarded records its reason code, so each score is fully
  explainable.
- A **missing review count is treated as 0 reviews** — a business Google
  shows no count for is almost always unreviewed.
- A **missing rating awards nothing** — an absent rating is not the same
  as a bad rating.
- Ranking: score desc, then fewer reviews first, then name (deterministic).

## Usage

```bash
# Rank the top 20 from a scraper CSV
python -m finder --input leads.csv --out first-customers.csv --top 20

# Also write JSON; only keep businesses scoring 50+
python -m finder --input leads.csv --out first-customers.csv --top 20 --json --min-score 50

# Works with the scraper's JSON output too
python -m finder --input leads.json --out first-customers.csv --top 10
```

Options:

| Flag | Default | Meaning |
|---|---|---|
| `--input` / `-i` | — (required) | Scraper CSV or JSON |
| `--out` / `-o` | `first-customers.csv` | Ranked output CSV |
| `--top` / `-n` | 20 | Keep only the top N |
| `--min-score` | 0 | Drop businesses below this score |
| `--json` | off | Also write a `.json` file next to the CSV |

## Output

Ranked CSV/JSON with:

| Column | Meaning |
|---|---|
| `rank` | 1 = best opportunity |
| `name` | Business name |
| `score` | 0–100 |
| `reasons` | Reason codes, `;`-joined |
| `outreach_angle` | One-line pitch angle for this business |
| `phone`, `website`, `address`, `category`, `rating`, `reviews`, `maps_url` | Contact + context |

Example (`examples/sample-first-customers.csv`, scored from the scraper's
real sample — generate it with `cp
../google-maps-scraper/examples/sample-leads.csv examples/sample-leads.csv`
then `python -m finder --input examples/sample-leads.csv --out
examples/sample-first-customers.csv --top 20`):

> **Sample status (29 Nov 2026):** the sample files are not yet in the
> repo — they depend on the scraper's live output, which could not run in
> this sandbox (Chromium download failed; system Chrome won't start under
> Playwright — see `examples/README.md`). No sample data was faked. The
> finder is verified by 18 unit tests plus an end-to-end run on synthetic
> data with hand-verified scores.

```csv
rank,name,score,reasons,outreach_angle,phone,website,address,category,rating,reviews,maps_url
1,...,95,NO_WEBSITE;NO_PHONE;FEW_REVIEWS;NO_HOURS;HIGH_NEED_CATEGORY,"No website — offer a Google Business Profile + website setup; Only 3 reviews — offer review + local SEO help",...
```

## Outreach

`templates/outreach-email.md` is a short, generic first-contact email for
guest-post / SEO services. Personalise it with the business's
`outreach_angle` — one specific gap beats ten generic claims. Keep volumes
low, one follow-up max, and never promise rankings you can't guarantee.

## Tests

```bash
python -m pytest tests/ -q
```

Tests use known inputs and assert exact expected scores/reasons — no
network, no browser.

## Layout

```
finder/
  __init__.py    package version
  scoring.py     scoring rules, ranking, CSV/JSON I/O
  cli.py         argparse CLI (python -m finder ...)
  __main__.py    python -m finder entry point
templates/
  outreach-email.md   generic first-contact email
tests/
  test_scoring.py     unit tests (exact scores/reasons)
examples/
  sample-leads.csv            input (copied from the scraper's real sample)
  sample-first-customers.csv  ranked output
```

## License

MIT — see `LICENSE`.
