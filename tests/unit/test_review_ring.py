"""Unit tests for NetworkX ReviewRingDetector (burst z-score & template cliques)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from bazaar_radar.evidence.review_ring import ReviewInput, ReviewRingDetector


def test_review_ring_detects_burst_and_template_clique() -> None:
    base = datetime(2026, 5, 1, 10, 0, tzinfo=UTC)
    reviews: list[ReviewInput] = []

    # 12 baseline days with 1 distinct organic review per day
    organic_samples = [
        "Battery lasts through a full workday without needing a midday top-up.",
        "Packaging arrived intact and the braided cable feels durable.",
        "Slightly heavier than advertised but fits inside my travel pouch.",
        "USB-C port negotiates 65W PD cleanly on my ThinkPad laptop.",
        "LED indicator is dim enough that it does not light up the bedroom.",
        "Shipping took four days to Isfahan, seller answered warranty questions.",
        "Gets mildly warm when dual ports run simultaneously at peak load.",
        "Foldable prongs make it convenient for carry-on luggage.",
        "Compared voltage output with a meter and numbers match the label.",
        "Box seal was unbroken and serial number verified on the brand site.",
        "Second port drops to 20W when primary laptop port is active.",
        "Decent value overall though a longer power cord would help.",
    ]
    for day, text in enumerate(organic_samples):
        reviews.append(
            ReviewInput(
                review_id=f"org-{day}",
                reviewer_id=f"u-org-{day}",
                target_id="prod-1",
                rating=4 if day % 2 == 0 else 5,
                text=text,
                created_at=base + timedelta(days=day),
            )
        )

    # Day 13: sudden 20-review 5-star burst using near-identical template text
    burst_day = base + timedelta(days=13)
    for idx in range(20):
        reviews.append(
            ReviewInput(
                review_id=f"bot-{idx}",
                reviewer_id=f"u-bot-{idx}",
                target_id="prod-1",
                rating=5,
                text="Amazing quality fast delivery best seller ever highly recommended product",
                created_at=burst_day + timedelta(minutes=idx),
            )
        )

    report = ReviewRingDetector().analyze(reviews)
    assert report.burst_flagged is True
    assert report.burst_z_score > 3.0
    assert len(report.template_clique_review_ids) == 20
    assert report.ring_risk_score >= 0.8


def test_review_ring_clean_organic_reviews_low_risk() -> None:
    base = datetime(2026, 5, 1, 10, 0, tzinfo=UTC)
    texts = [
        "Charging speed reached 45W on my phone cable feels sturdy.",
        "Arrived in two days, box was slightly dented but adapter works.",
        "Gets a bit warm when charging laptop and phone together.",
        "Good value compared to the original brand brick.",
    ]
    reviews = [
        ReviewInput(
            review_id=f"r-{i}",
            reviewer_id=f"user-{i}",
            target_id="prod-2",
            rating=4,
            text=txt,
            created_at=base + timedelta(days=i),
        )
        for i, txt in enumerate(texts)
    ]
    report = ReviewRingDetector().analyze(reviews)
    assert report.burst_flagged is False
    assert report.template_clique_review_ids == []
    assert report.ring_risk_score == 0.0
