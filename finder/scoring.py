"""Lead scoring for first-customer-finder.

A "first customer" here means: a real local business that is easy to find
on Google Maps but has a thin online presence — no website, few reviews,
no phone or hours listed. Those businesses are the most likely to pay for
a first SEO / website / Google Business Profile job, because the gap is
obvious and the fix is cheap.

Scoring (max 100 points):

    Rule                                Points  Reason code
    ----------------------------------  ------  ----------------------
    No website listed                   +40     NO_WEBSITE
    No phone listed                     +15     NO_PHONE
    Fewer than 10 reviews               +25     FEW_REVIEWS
    Rating below 4.0                    +10     LOW_RATING
    No opening hours listed             +5      NO_HOURS
    Category in the high-need set       +5      HIGH_NEED_CATEGORY

Every point awarded records its reason code, so the score is fully
explainable. A missing review count is treated as 0 reviews (a business
Google shows no count for is almost always unreviewed); a missing rating
awards nothing — an absent rating is not the same as a bad rating.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Scoring rules
# ---------------------------------------------------------------------------

POINTS_NO_WEBSITE = 40
POINTS_NO_PHONE = 15
POINTS_FEW_REVIEWS = 25
POINTS_LOW_RATING = 10
POINTS_NO_HOURS = 5
POINTS_HIGH_NEED_CATEGORY = 5

MAX_SCORE = (
    POINTS_NO_WEBSITE
    + POINTS_NO_PHONE
    + POINTS_FEW_REVIEWS
    + POINTS_LOW_RATING
    + POINTS_NO_HOURS
    + POINTS_HIGH_NEED_CATEGORY
)

FEW_REVIEWS_THRESHOLD = 10
LOW_RATING_THRESHOLD = 4.0

#: Categories that usually need local-SEO / website help first. Matched as
#: case-insensitive substrings against the business category, so "Dental
#: clinic" matches "dental" and "Restaurant" matches "restaurant".
HIGH_NEED_KEYWORDS = {
    "dentist", "dental", "clinic", "doctor", "physician", "pharmacy",
    "restaurant", "cafe", "coffee", "bakery", "caterer", "food",
    "salon", "barber", "spa", "beauty",
    "plumber", "electrician", "mechanic", "auto repair", "carpenter",
    "painter", "contractor", "cleaning", "pest control", "moving",
    "lawyer", "attorney", "real estate", "gym", "fitness", "yoga",
    "hotel", "guest house", "travel", "photographer", "tutor", "school",
    "boutique", "tailor", "florist", "jeweller", "jeweler", "optician",
    "veterinarian", "vet ", "pet ", "laundry", "printing", "mobile",
    "computer", "electronics", "interior", "architect", "wedding", "event",
}

#: Output columns, in order.
OUTPUT_COLUMNS = [
    "rank",
    "name",
    "score",
    "reasons",
    "outreach_angle",
    "phone",
    "website",
    "address",
    "category",
    "rating",
    "reviews",
    "maps_url",
]


# ---------------------------------------------------------------------------
# Normalisation helpers
# ---------------------------------------------------------------------------

def _blank(value: Any) -> bool:
    """True when a scraped field is missing/empty."""
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip() in ("", "None", "null", "-")
    return False


def _to_float(value: Any) -> float | None:
    if _blank(value):
        return None
    try:
        return float(str(value).strip().replace(",", ""))
    except ValueError:
        return None


def _to_int(value: Any) -> int | None:
    number = _to_float(value)
    return int(number) if number is not None else None


def is_high_need_category(category: Any) -> bool:
    """True when the category contains a high-need keyword."""
    if _blank(category):
        return False
    text = str(category).strip().lower()
    return any(keyword in text for keyword in HIGH_NEED_KEYWORDS)


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------

def score_business(business: dict[str, Any]) -> dict[str, Any]:
    """Score one business dict (scraper CSV/JSON row) -> scored dict.

    Returns the business fields plus ``score`` (0–100), ``reasons`` (list
    of reason codes, highest-value first) and ``outreach_angle`` (a
    one-line pitch angle).
    """
    score = 0
    reasons: list[str] = []

    if _blank(business.get("website")):
        score += POINTS_NO_WEBSITE
        reasons.append("NO_WEBSITE")
    if _blank(business.get("phone")):
        score += POINTS_NO_PHONE
        reasons.append("NO_PHONE")

    reviews = _to_int(business.get("reviews"))
    # Missing review count = treated as 0 reviews (unreviewed business).
    if reviews is None:
        reviews = 0
    if reviews < FEW_REVIEWS_THRESHOLD:
        score += POINTS_FEW_REVIEWS
        reasons.append("FEW_REVIEWS")

    rating = _to_float(business.get("rating"))
    if rating is not None and rating < LOW_RATING_THRESHOLD:
        score += POINTS_LOW_RATING
        reasons.append("LOW_RATING")

    if _blank(business.get("hours")):
        score += POINTS_NO_HOURS
        reasons.append("NO_HOURS")
    if is_high_need_category(business.get("category")):
        score += POINTS_HIGH_NEED_CATEGORY
        reasons.append("HIGH_NEED_CATEGORY")

    scored = dict(business)
    scored["score"] = score
    scored["reasons"] = reasons
    scored["outreach_angle"] = outreach_angle(scored, reviews, rating)
    return scored


def outreach_angle(scored: dict[str, Any], reviews: int, rating: float | None) -> str:
    """One-line outreach angle built from the business's top reasons.

    Priority: no website first (biggest, clearest offer), then few reviews,
    then no phone, then low rating, then missing hours.
    """
    reasons = scored.get("reasons") or []
    name = (scored.get("name") or "this business").strip()
    angles: list[str] = []
    if "NO_WEBSITE" in reasons:
        angles.append("No website — offer a Google Business Profile + website setup")
    if "FEW_REVIEWS" in reasons:
        angles.append(f"Only {reviews} review{'s' if reviews != 1 else ''} — offer review + local SEO help")
    if "NO_PHONE" in reasons:
        angles.append("No phone listed — offer a profile fix so customers can call")
    if "LOW_RATING" in reasons:
        angles.append(f"Rating {rating} — offer reputation + review help")
    if "NO_HOURS" in reasons:
        angles.append("No hours listed — offer a profile completeness fix")
    if not angles:
        return f"{name} looks well set up online — offer guest-post / content help instead"
    # Keep it to one line: lead with the strongest angle, add the second.
    return angles[0] + ("; " + angles[1] if len(angles) > 1 else "")


# ---------------------------------------------------------------------------
# Ranking + I/O
# ---------------------------------------------------------------------------

def rank_businesses(businesses: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Score every business and rank: score desc, reviews asc, name asc.

    Reviews ascending breaks ties toward the needier business; name makes
    the order deterministic.
    """
    scored = [score_business(b) for b in businesses]
    scored.sort(key=lambda b: (-b["score"], _to_int(b.get("reviews")) or 0,
                               (b.get("name") or "").lower()))
    for i, entry in enumerate(scored, start=1):
        entry["rank"] = i
    return scored


def load_leads(path: str | Path) -> list[dict[str, Any]]:
    """Load scraper output (CSV or JSON) into a list of dicts."""
    path = Path(path)
    if path.suffix.lower() == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data = data.get("businesses", data.get("results", []))
        return [dict(row) for row in data]
    with path.open(newline="", encoding="utf-8") as fh:
        return [dict(row) for row in csv.DictReader(fh)]


def _output_row(entry: dict[str, Any]) -> dict[str, Any]:
    reasons = entry.get("reasons") or []
    return {
        "rank": entry.get("rank"),
        "name": entry.get("name"),
        "score": entry.get("score"),
        "reasons": ";".join(reasons),
        "outreach_angle": entry.get("outreach_angle"),
        "phone": entry.get("phone"),
        "website": entry.get("website"),
        "address": entry.get("address"),
        "category": entry.get("category"),
        "rating": entry.get("rating"),
        "reviews": entry.get("reviews"),
        "maps_url": entry.get("maps_url"),
    }


def write_csv(ranked: list[dict[str, Any]], path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()
        for entry in ranked:
            row = _output_row(entry)
            writer.writerow({c: ("" if row.get(c) is None else row.get(c)) for c in OUTPUT_COLUMNS})
    return path


def write_json(ranked: list[dict[str, Any]], path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = [_output_row(entry) for entry in ranked]
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return path
