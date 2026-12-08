"""Unit tests for 64-bit SimHash clustering, MinHashLSH, and multilingual slop scoring."""

from __future__ import annotations

from bazaar_radar.evidence.anti_slop import (
    AntiSlopEngine,
    DocumentInput,
    compute_simhash_64,
    hamming_distance,
)


def test_simhash_near_duplicate_hamming_distance() -> None:
    a = (
        "This 65W GaN USB-C charger stays remarkably cool during two hours of continuous "
        "laptop and phone charging tests on our bench with stable voltage ripple and zero "
        "coil whine under full load. The matte casing resists fingerprints and the dual "
        "USB-C ports negotiate PD 3.0 cleanly across multiple devices without thermal throttling."
    )
    b = (
        "This 65W GaN USB-C charger stays remarkably cool during two hours of continuous "
        "laptop and phone charging tests on our bench with stable voltage ripple and zero "
        "coil whine under full load! The matte casing resists fingerprints and the dual "
        "USB-C ports negotiate PD 3.0 cleanly across multiple devices without thermal throttling?"
    )
    h_a = compute_simhash_64(a)
    h_b = compute_simhash_64(b)
    assert hamming_distance(h_a, h_b) <= 4


def test_anti_slop_clusters_duplicates_and_penalizes_promo_en() -> None:
    engine = AntiSlopEngine(locale="en")
    docs = [
        DocumentInput(
            doc_id="slop-1",
            text=(
                "In today's fast-paced world this charger is a game changer with "
                "revolutionary design and unmatched quality click here to buy now."
            ),
            domain="promo1.example",
        ),
        DocumentInput(
            doc_id="slop-2-dup",
            text=(
                "In today's fast-paced world this charger is a game changer with "
                "revolutionary design and unmatched quality click here to buy now!"
            ),
            domain="promo2.example",
        ),
        DocumentInput(
            doc_id="honest-1",
            text=(
                "Measured 63W sustained output on USB-C port. However, after 40 minutes "
                "there is noticeable overheating near the prongs."
            ),
            domain="lab.example",
        ),
    ]
    res = engine.deduplicate_and_score(docs)
    assert res.unique_clusters == 2
    by_id = {d.doc_id: d for d in res.documents}
    assert by_id["slop-1"].is_slop is True
    assert by_id["slop-1"].weight == 0.15
    assert by_id["slop-2-dup"].is_duplicate is True
    assert by_id["slop-2-dup"].weight == 0.0
    assert by_id["honest-1"].is_slop is False
    assert by_id["honest-1"].weight == 1.0


def test_anti_slop_persian_promo_vs_caveat() -> None:
    engine = AntiSlopEngine(locale="fa")
    promo = "این رپورتاژ آگهی فرصت استثنایی خرید با کیفیت بی‌نظیر و تضمین‌شده است."
    balanced = "فرصت استثنایی خرید معرفی شد اما بعد از دو هفته باتری ضعیف شد و مرجوع کردم."
    is_slop_promo, signals = engine.detect_slop_signals(promo)
    is_slop_balanced, _ = engine.detect_slop_signals(balanced)
    assert is_slop_promo is True
    assert len(signals) >= 2
    assert is_slop_balanced is False


def test_anti_slop_handles_duplicate_doc_ids_without_error() -> None:
    engine = AntiSlopEngine(locale="en")
    docs = [
        DocumentInput(
            doc_id="same-id",
            text="First unique technical review of the 65W charger thermal performance.",
        ),
        DocumentInput(
            doc_id="same-id",
            text="Completely different smartphone battery endurance benchmark in cold weather.",
        ),
    ]
    res = engine.deduplicate_and_score(docs)
    assert len(res.documents) == 2
    assert res.unique_clusters == 2
