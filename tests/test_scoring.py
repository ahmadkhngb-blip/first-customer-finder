"""Unit tests for the scoring rules in finder/scoring.py.

Known inputs -> exact expected scores and reason codes. No network,
no browser, no files needed (except the I/O round-trip test, which uses
a tmp dir).
"""

import csv
import json

from finder.scoring import (
    MAX_SCORE,
    is_high_need_category,
    load_leads,
    outreach_angle,
    rank_businesses,
    score_business,
    write_csv,
    write_json,
)


def business(**overrides):
    """A complete business with everything present (score 0 baseline)."""
    base = {
        "name": "Well Set Up Ltd",
        "category": "Consulting firm",
        "rating": "4.8",
        "reviews": "120",
        "address": "1 Main Street",
        "phone": "+92 300 1234567",
        "website": "https://example.com",
        "hours": "Mon–Fri 9am–5pm",
        "maps_url": "https://maps.example/1",
    }
    base.update(overrides)
    return base


# --- individual rules ------------------------------------------------------
def test_perfect_business_scores_zero():
    scored = score_business(business())
    assert scored["score"] == 0
    assert scored["reasons"] == []


def test_no_website_is_40():
    scored = score_business(business(website=""))
    assert scored["score"] == 40
    assert scored["reasons"] == ["NO_WEBSITE"]


def test_no_phone_is_15():
    scored = score_business(business(phone=None))
    assert scored["score"] == 15
    assert scored["reasons"] == ["NO_PHONE"]


def test_few_reviews_threshold():
    assert score_business(business(reviews="9"))["score"] == 25
    assert score_business(business(reviews="10"))["score"] == 0
    assert score_business(business(reviews="0"))["score"] == 25


def test_missing_reviews_counts_as_zero():
    scored = score_business(business(reviews=""))
    assert scored["score"] == 25
    assert "FEW_REVIEWS" in scored["reasons"]


def test_low_rating_threshold():
    assert score_business(business(rating="3.9"))["score"] == 10
    assert score_business(business(rating="4.0"))["score"] == 0


def test_missing_rating_awards_nothing():
    scored = score_business(business(rating=""))
    assert scored["score"] == 0
    assert "LOW_RATING" not in scored["reasons"]


def test_no_hours_is_5():
    scored = score_business(business(hours=""))
    assert scored["score"] == 5
    assert scored["reasons"] == ["NO_HOURS"]


def test_high_need_category_is_5():
    scored = score_business(business(category="Dentist"))
    assert scored["score"] == 5
    assert scored["reasons"] == ["HIGH_NEED_CATEGORY"]
    # Substring + case-insensitive matching.
    assert score_business(business(category="DENTAL CLINIC"))["score"] == 5
    assert score_business(business(category="Consulting firm"))["score"] == 0


def test_max_score_is_100():
    assert MAX_SCORE == 100
    worst = business(
        website="", phone="", reviews="3", rating="3.2", hours="",
        category="Restaurant",
    )
    scored = score_business(worst)
    assert scored["score"] == 100
    assert scored["reasons"] == [
        "NO_WEBSITE", "NO_PHONE", "FEW_REVIEWS",
        "LOW_RATING", "NO_HOURS", "HIGH_NEED_CATEGORY",
    ]


def test_blank_variants_count_as_missing():
    for blank in ("", "   ", "None", "null", "-", None):
        scored = score_business(business(website=blank))
        assert "NO_WEBSITE" in scored["reasons"], blank


# --- outreach angles -------------------------------------------------------
def test_outreach_angle_no_website_first():
    scored = score_business(business(website="", reviews="3"))
    assert scored["outreach_angle"].startswith(
        "No website — offer a Google Business Profile + website setup"
    )
    assert "Only 3 reviews" in scored["outreach_angle"]


def test_outreach_angle_few_reviews_only():
    scored = score_business(business(reviews="3"))
    assert scored["outreach_angle"].startswith("Only 3 reviews")


def test_outreach_angle_well_set_up():
    scored = score_business(business())
    assert "well set up" in scored["outreach_angle"]


# --- ranking ---------------------------------------------------------------
def test_ranking_order_and_tiebreak():
    leads = [
        business(name="Mid", website="", reviews="50"),            # 40
        business(name="Best", website="", reviews="2"),            # 40+25=65
        business(name="Tie A", website="", reviews="5"),           # 65, tie -> fewer reviews first
        business(name="Tie B", website="", reviews="2"),           # 65, same reviews -> name order
        business(name="Worst", website="https://x.com", reviews="200"),  # 0
    ]
    ranked = rank_businesses(leads)
    assert [r["name"] for r in ranked] == ["Best", "Tie B", "Tie A", "Mid", "Worst"]
    assert [r["score"] for r in ranked] == [65, 65, 65, 40, 0]
    assert [r["rank"] for r in ranked] == [1, 2, 3, 4, 5]


def test_high_need_category_helper():
    assert is_high_need_category("Restaurant") is True
    assert is_high_need_category("Plumber") is True
    assert is_high_need_category("Consulting firm") is False
    assert is_high_need_category("") is False
    assert is_high_need_category(None) is False


# --- I/O -------------------------------------------------------------------
def test_load_leads_csv_and_json(tmp_path):
    rows = [business(name="A"), business(name="B", website="")]
    csv_path = tmp_path / "leads.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    assert [r["name"] for r in load_leads(csv_path)] == ["A", "B"]

    json_path = tmp_path / "leads.json"
    json_path.write_text(json.dumps(rows), encoding="utf-8")
    assert [r["name"] for r in load_leads(json_path)] == ["A", "B"]


def test_write_csv_and_json_roundtrip(tmp_path):
    ranked = rank_businesses([business(name="A", website=""), business(name="B")])
    csv_path = write_csv(ranked, tmp_path / "out.csv")
    with csv_path.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert rows[0]["rank"] == "1"
    assert rows[0]["name"] == "A"
    assert rows[0]["score"] == "40"
    assert rows[0]["reasons"] == "NO_WEBSITE"
    assert "No website" in rows[0]["outreach_angle"]

    json_path = write_json(ranked, tmp_path / "out.json")
    data = json.loads(json_path.read_text(encoding="utf-8"))
    assert data[0]["name"] == "A"
    assert data[0]["score"] == 40
    assert data[1]["rank"] == 2
