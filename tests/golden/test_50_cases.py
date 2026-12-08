"""50-case multilingual (25 fa + 25 en) Golden Calibration & Zero-Bias Regression Suite."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from bazaar_radar.evidence.anti_slop import AntiSlopEngine
from bazaar_radar.evidence.truth_verifier import OfferCandidate, rank_offers
from bazaar_radar.normalizer.engine import normalize_query

# 25 Persian golden cases: (query, expected_term, expected_currency, expected_amount_minor)
FA_GOLDEN_CASES: list[tuple[str, str | None, str | None, int | None]] = [
    ("شارژر فست شارژ ۶۵ وات ۲.۵ میلیون تومان", "fast_charging", "IRT", 2_500_000),
    ("شارژر تایپ سی ۱,۴۵۰,۰۰۰ تومان", "usb_c", "IRT", 1_450_000),
    ("آداپتور شارژ سریع ۱۵,۰۰۰,۰۰۰ ریال", "charger", "IRT", 1_500_000),
    ("پاوربانک ۲۰۰۰۰ قیمت ۱.۸ میلیون تومن", "power_bank", "IRT", 1_800_000),
    ("پاور بانک تایپ سی ۹۵۰ هزار تومان", "power_bank", "IRT", 950_000),
    ("هندزفری بلوتوثی حذف نویز ۳ میلیون تومان", "wireless_earbuds", "IRT", 3_000_000),
    ("ایرباد نویز کنسلینگ ۲,۲۰۰,۰۰۰ تومان", "active_noise_cancellation", "IRT", 2_200_000),
    ("گوشی آکبند رجیستر شده ۴۵ میلیون تومان", "registered_imei", "IRT", 45_000_000),
    ("موبایل پلمپ گارانتی شرکتی ۳۲,۰۰۰,۰۰۰ تومان", "official_warranty", "IRT", 32_000_000),
    ("گوشی استوک کارکرده ۱۸ میلیون تومن", "refurbished", "IRT", 18_000_000),
    ("ساعت ضد آب ۵ میلیون تومان", "water_resistant", "IRT", 5_000_000),
    ("کابل تایپ سی ۲۵۰ هزار تومان", "usb_c", "IRT", 250_000),
    ("کابل یو اس بی سی ۳۵۰,۰۰۰ تومان", "usb_c", "IRT", 350_000),
    ("شارژر ۶۵ وات ۱۲,۵۰۰,۰۰۰ ریال", "charger", "IRT", 1_250_000),
    ("گوشی ریجستر شده ۵۰۰ دلار", "registered_imei", "USD", 50_000),
    ("پاوربانک ۴۰ یورو", "power_bank", "EUR", 4_000),
    ("شارژر فست شارژ ۸۰۰ هزار تومن", "fast_charging", "IRT", 800_000),
    ("موبایل کارکرده ۹.۵ میلیون تومان", "used", "IRT", 9_500_000),
    ("هندزفری بلوتوثی ۱.۲ میلیون تومان", "wireless_earbuds", "IRT", 1_200_000),
    ("گوشی پلمپ ۲۸۰,۰۰۰,۰۰۰ ریال", "factory_sealed", "IRT", 28_000_000),
    ("شارژر تایپ سی ۱,۰۰۰,۰۰۰ تومان", "charger", "IRT", 1_000_000),
    ("ایرباد ضد آب ۴.۵ میلیون تومان", "water_resistant", "IRT", 4_500_000),
    ("پاوربانک آکبند ۲ میلیون تومان", "brand_new", "IRT", 2_000_000),
    ("گوشی گارانتی شرکتی ۶۰ میلیون تومان", "official_warranty", "IRT", 60_000_000),
    ("شارژر فست شارژ تایپ سی ۱.۵ میلیون تومان", "usb_c", "IRT", 1_500_000),
]

# 25 English golden cases: (query, expected_term, expected_currency, expected_amount_minor)
EN_GOLDEN_CASES: list[tuple[str, str | None, str | None, int | None]] = [
    ("Fast charge Type-C adapter $39.99", "fast_charging", "USD", 3999),
    ("Quick charge USB C brick $29.50", "usb_c", "USD", 2950),
    ("65W GaN powerbank €45.00", "power_bank", "EUR", 4500),
    ("Power bank 20000mAh $55", "power_bank", "USD", 5500),
    ("Wireless earbuds ANC $129.99", "active_noise_cancellation", "USD", 12999),
    ("TWS noise cancelling headphones €199", "wireless_earbuds", "EUR", 19900),
    ("NVMe SSD 1TB $89.99", "nvme_ssd", "USD", 8999),
    ("2TB SSD external drive $149", "solid_state_drive", "USD", 14900),
    ("32GB RAM DDR5 kit $110", "memory_ram", "USD", 11000),
    ("Refurb laptop OLED $899", "refurbished", "USD", 89900),
    ("Open box AMOLED smartphone $650", "open_box", "USD", 65000),
    ("Waterproof earbuds $79.95", "water_resistant", "USD", 7995),
    ("Type-C hub €35.50", "usb_c", "EUR", 3550),
    ("Fast charging power bank $42", "fast_charging", "USD", 4200),
    ("Gaming laptop $1.5k", None, "USD", 150000),
    ("Workstation monitor €1.2k", None, "EUR", 120000),
    ("ANC earbuds open box $99", "open_box", "USD", 9900),
    ("Refurb Type C charger $19.99", "refurbished", "USD", 1999),
    ("AMOLED tablet €499.99", "amoled_display", "EUR", 49999),
    ("OLED TV $1,299.00", "oled_display", "USD", 129900),
    ("Powerbank waterproof $64.00", "water_resistant", "USD", 6400),
    ("NVMe drive $75 USD", "nvme_ssd", "USD", 7500),
    ("TWS earbuds €59", "wireless_earbuds", "EUR", 5900),
    ("Fast charge adapter 1.5m IRT", "fast_charging", "IRT", 1_500_000),
    ("USB C cable 250k toman", "usb_c", "IRT", 250_000),
]


def test_golden_suite_has_exactly_50_cases() -> None:
    assert len(FA_GOLDEN_CASES) == 25
    assert len(EN_GOLDEN_CASES) == 25


@pytest.mark.parametrize(
    ("query", "expected_term", "expected_currency", "expected_amount"),
    FA_GOLDEN_CASES,
)
def test_golden_fa_case(
    query: str,
    expected_term: str | None,
    expected_currency: str | None,
    expected_amount: int | None,
) -> None:
    res = normalize_query(query, locale="fa")
    if expected_term is not None:
        assert expected_term in res.canonical_terms
    if expected_currency is not None and expected_amount is not None:
        assert res.extracted_money is not None
        assert res.extracted_money.currency == expected_currency
        assert res.extracted_money.amount_minor == expected_amount


@pytest.mark.parametrize(
    ("query", "expected_term", "expected_currency", "expected_amount"),
    EN_GOLDEN_CASES,
)
def test_golden_en_case(
    query: str,
    expected_term: str | None,
    expected_currency: str | None,
    expected_amount: int | None,
) -> None:
    res = normalize_query(query, locale="en")
    if expected_term is not None:
        assert expected_term in res.canonical_terms
    if expected_currency is not None and expected_amount is not None:
        assert res.extracted_money is not None
        assert res.extracted_money.currency == expected_currency
        assert res.extracted_money.amount_minor == expected_amount


def test_zero_bias_ranking_regression() -> None:
    """Zero-Bias Gate: flipping commercial/sponsored flags MUST NOT alter offer ranking."""
    now = datetime(2026, 6, 15, 12, 0, tzinfo=UTC)

    baseline_offers = [
        OfferCandidate(
            seller_key="seller-alpha",
            variant_id="gan-65w",
            truth_score=0.94,
            spec_match_ratio=1.0,
            observed_at=now - timedelta(hours=2),
            is_affiliated_marketplace=False,
            sponsored=False,
        ),
        OfferCandidate(
            seller_key="seller-beta",
            variant_id="gan-65w",
            truth_score=0.81,
            spec_match_ratio=0.90,
            observed_at=now - timedelta(hours=6),
            is_affiliated_marketplace=True,
            sponsored=True,
        ),
        OfferCandidate(
            seller_key="seller-gamma",
            variant_id="gan-65w",
            truth_score=0.88,
            spec_match_ratio=0.95,
            observed_at=now - timedelta(hours=1),
            is_affiliated_marketplace=False,
            sponsored=False,
        ),
        OfferCandidate(
            seller_key="seller-delta",
            variant_id="gan-65w",
            truth_score=0.72,
            spec_match_ratio=0.80,
            observed_at=now - timedelta(hours=18),
            is_affiliated_marketplace=True,
            sponsored=True,
        ),
    ]

    # Flip all commercial flags (affiliated & sponsored) on every offer
    flipped_offers = [
        offer.model_copy(
            update={
                "is_affiliated_marketplace": not offer.is_affiliated_marketplace,
                "sponsored": not offer.sponsored,
            }
        )
        for offer in baseline_offers
    ]

    ranked_baseline = rank_offers(baseline_offers, now=now)
    ranked_flipped = rank_offers(flipped_offers, now=now)

    assert [r.seller_key for r in ranked_baseline] == [r.seller_key for r in ranked_flipped]
    assert [r.rank_score for r in ranked_baseline] == [r.rank_score for r in ranked_flipped]
    # Highest truth+freshness+spec offer must rank #1 regardless of commercial status
    assert ranked_baseline[0].seller_key == "seller-alpha"

    # Promotional sponsored copy must be strictly penalized below honest technical copy
    en_slop = AntiSlopEngine(locale="en")
    is_slop_promo, _ = en_slop.detect_slop_signals(
        "Sponsored review: this game changer has unmatched quality, click here to buy now!"
    )
    is_slop_honest, _ = en_slop.detect_slop_signals(
        "Measured 65W PD output; however, coil whine is audible at 15W load."
    )
    assert is_slop_promo is True
    assert is_slop_honest is False
