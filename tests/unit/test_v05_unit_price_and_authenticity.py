"""Unit & adversarial tests for Phase 3 (Unit-Price/Shrinkflation) and Phase 5 (Authenticity)."""

from __future__ import annotations

import time

from bazaar_radar.evidence.authenticity import assess_offer_authenticity
from bazaar_radar.regret.unit_price import (
    compute_unit_price,
    detect_shrinkflation,
    extract_net_quantity,
)


def test_bilingual_quantity_and_unit_price_normalization() -> None:
    q_comp = extract_net_quantity("پک 3 x 50ml سرم آبرسان")
    assert q_comp is not None
    assert q_comp.unit_family == "volume"
    assert q_comp.base_value == 150.0

    q_kg = extract_net_quantity("قهوه دانه 1.2 کیلوگرم")
    assert q_kg is not None
    assert q_kg.unit_family == "mass"
    assert q_kg.base_value == 1200.0

    # Compare 30ml @ 450,000 IRT vs 50ml @ 500,000 IRT (30ml is 50% more expensive per 100ml!)
    up_30 = compute_unit_price(450_000, "IRT", "کرم ضدآفتاب 30 میل")
    up_50 = compute_unit_price(500_000, "IRT", "کرم ضدآفتاب 50 میل")
    assert up_30 is not None and up_50 is not None
    assert up_30.unit_price_minor == 1_500_000.0
    assert up_50.unit_price_minor == 1_000_000.0
    assert up_30.unit_price_minor > up_50.unit_price_minor


def test_shrinkflation_detection() -> None:
    verdict = detect_shrinkflation(
        current_price_minor=120_000,
        current_text="پودر لباسشویی 420 گرم",
        prior_price_minor=120_000,
        prior_text="پودر لباسشویی 500 گرم",
        currency="IRT",
    )
    assert verdict is not None
    assert verdict.is_shrinkflation is True
    assert verdict.reason_code == "SHRINKFLATION_DETECTED"
    assert verdict.quantity_drop_pct == 16.0
    assert verdict.effective_unit_price_increase_pct > 18.0

    # Same pack size -> no shrinkflation
    clean = detect_shrinkflation(120_000, "500g coffee", 115_000, "500g coffee", currency="USD")
    assert clean is not None
    assert clean.is_shrinkflation is False


def test_counterfeit_repack_and_physical_sanity_guard() -> None:
    # 1. Title claims original while description hides "های کپی"
    res_fake = assess_offer_authenticity(
        title="ایرپاد پرو اپل اصلی اورجینال",
        description="نسخه های کپی گرید A بدون جعبه با گارانتی شرکتی",
        price_minor=1_200_000,
        category_median_minor=9_000_000,
    )
    assert res_fake.risk_level == "high"
    codes = {s.code for s in res_fake.signals}
    assert "COUNTERFEIT_LEXICAL_CONFLICT" in codes
    assert "PRICE_FLOOR_ANOMALY" in codes
    assert "WEAK_WARRANTY_CLAIM" in codes
    assert len(res_fake.why_not_reasons) >= 2

    # 2. Physically impossible powerbank: 20000mAh weighing 110g
    res_phys = assess_offer_authenticity(
        title="Powerbank 20000mAh Slim",
        weight_g=110.0,
        capacity_mah=20000,
    )
    assert res_phys.risk_level == "high"
    assert any(s.code == "PHYSICAL_SPEC_IMPOSSIBLE" for s in res_phys.signals)

    # 3. 10x currency scale typo (e.g. 10% of median) is NOT misclassified as counterfeit floor
    res_typo = assess_offer_authenticity(
        title="Anker 65W GaN Charger",
        price_minor=200_000,
        category_median_minor=2_000_000,
        weight_g=120.0,
        wattage_w=65,
    )
    assert res_typo.risk_level == "low"
    assert not any(s.code == "PRICE_FLOOR_ANOMALY" for s in res_typo.signals)


def test_unit_price_and_authenticity_latency() -> None:
    start = time.perf_counter()
    for _ in range(300):
        compute_unit_price(450_000, "IRT", "سرم آبرسان 30 میل")
        assess_offer_authenticity(
            title="شارژر انکر 65 وات اصلی",
            description="گارانتی اصلی",
            price_minor=2_100_000,
            category_median_minor=2_200_000,
            weight_g=115.0,
            wattage_w=65,
        )
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    assert (elapsed_ms / 300.0) < 0.5
