# examples/

Sample input/output for the finder — **not yet generated in this sandbox**.

## How to generate them

First generate the scraper sample (see
`../google-maps-scraper/examples/README.md`), copy it here, then rank it:

```bash
cp ../google-maps-scraper/examples/sample-leads.csv examples/sample-leads.csv
python -m finder --input examples/sample-leads.csv \
    --out examples/sample-first-customers.csv --top 20
```

## Why the samples are missing (29 Nov 2026)

The samples depend on the scraper's live output, and the scraper's live
test could not run in this sandbox: the Playwright Chromium download
failed (`Download failure, code=1`) and the only system Chrome refuses to
start under Playwright (`Hatch WebGL domain policy is required for
browser startup`, exit code 13). No sample data was faked.

The finder itself is fully verified: 18 unit tests pass (exact scores and
reason codes), and the CLI was tested end-to-end on synthetic data with
all scores hand-verified (e.g. a no-website / no-phone / 3-review dentist
scores exactly 90).
