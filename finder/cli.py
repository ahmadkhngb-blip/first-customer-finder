"""CLI for first-customer-finder.

Example:
    python -m finder --input leads.csv --out first-customers.csv --top 20
    python -m finder --input leads.csv --out first-customers.csv --top 20 --json
    python -m finder --input leads.json --out first-customers.csv --min-score 50
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .scoring import load_leads, rank_businesses, write_csv, write_json


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="finder",
        description="Rank Google Maps businesses as first-customer opportunities.",
    )
    parser.add_argument("--input", "-i", required=True,
                        help="Scraper output: leads.csv or leads.json")
    parser.add_argument("--out", "-o", default="first-customers.csv",
                        help="Output ranked CSV path (default: first-customers.csv)")
    parser.add_argument("--top", "-n", type=int, default=20,
                        help="Keep only the top N businesses (default: 20)")
    parser.add_argument("--min-score", type=int, default=0,
                        help="Drop businesses scoring below this (default: 0)")
    parser.add_argument("--json", action="store_true",
                        help="Also write a JSON file next to the CSV")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.top < 1:
        print("--top must be at least 1", file=sys.stderr)
        return 2
    if not 0 <= args.min_score <= 100:
        print("--min-score must be between 0 and 100", file=sys.stderr)
        return 2

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"ERROR: input file not found: {input_path}", file=sys.stderr)
        return 2

    leads = load_leads(input_path)
    if not leads:
        print(f"No businesses found in {input_path}", file=sys.stderr)
        return 1

    ranked = rank_businesses(leads)
    if args.min_score:
        ranked = [r for r in ranked if r["score"] >= args.min_score]
    ranked = ranked[: args.top]
    # Re-rank after filtering so rank numbers stay 1..N.
    for i, entry in enumerate(ranked, start=1):
        entry["rank"] = i

    out_csv = Path(args.out)
    write_csv(ranked, out_csv)
    print(f"Scored {len(leads)} businesses, wrote top {len(ranked)} to {out_csv}")
    if args.json:
        out_json = out_csv.with_suffix(".json")
        write_json(ranked, out_json)
        print(f"Wrote top {len(ranked)} to {out_json}")

    for entry in ranked[:5]:
        reasons = ";".join(entry.get("reasons") or [])
        print(f"  #{entry['rank']} [{entry['score']}] {entry.get('name')} "
              f"({entry.get('category')}) — {reasons}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
