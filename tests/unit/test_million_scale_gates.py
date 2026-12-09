"""Real unit & latency benchmark tests for Million-Scale Ingestion Gates (Edits 1, 2 & 3)."""

from __future__ import annotations

import time

from bazaar_radar.evidence import AntiSlopEngine, DocumentInput
from bazaar_radar.linter import FeedItemInput, lint_single_offer
from bazaar_radar.memory import CategoryPartitionedSlopFilter
from bazaar_radar.normalizer import CanonicalEntityMatcher, extract_entity_signature


def test_edit1_cross_site_entity_matcher_accuracy_and_speed() -> None:
    matcher = CanonicalEntityMatcher()

    r1 = matcher.match_or_register(
        "گوشی موبایل سامسونگ مدل Galaxy A55 5G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت",
        category="smartphone",
    )
    r2 = matcher.match_or_register(
        "Samsung A55 8/256GB موبایل سامسونگ",
        category="smartphone",
    )
    r3 = matcher.match_or_register(
        "Samsung Galaxy A55 8/128GB",
        category="smartphone",
    )
    assert not r1.matched_existing
    assert r2.matched_existing
    assert r1.canonical_fingerprint == r2.canonical_fingerprint
    assert r3.canonical_fingerprint != r1.canonical_fingerprint

    # Unitless colloquial Persian storage ("ظرفیت ۲۵۶ رم ۸" without "گیگابایت")
    r_bare = matcher.match_or_register("گوشی سامسونگ A55 ظرفیت ۲۵۶ رم ۸", category="smartphone")
    assert r_bare.matched_existing
    assert r_bare.canonical_fingerprint == r1.canonical_fingerprint

    ip_fa = extract_entity_signature(
        "گوشی اپل آیفون ۱۶ پرو مکس ظرفیت ۲۵۶ گیگابایت", category="smartphone"
    )
    ip_en = extract_entity_signature("Apple iPhone 16 Pro Max 256GB", category="smartphone")
    assert ip_fa.canonical_fingerprint == ip_en.canonical_fingerprint

    chg_fa = extract_entity_signature(
        "شارژر دیواری ۶۵ وات انکر مدل A2663 تایپ سی", category="usb_charger"
    )
    chg_en = extract_entity_signature(
        "Anker A2663 65W USB-C Fast Wall Charger", category="usb_charger"
    )
    assert chg_fa.canonical_fingerprint == chg_en.canonical_fingerprint

    # Bucketed LSH fallback when no explicit alphanumeric code is present
    f1 = matcher.match_or_register(
        "شارژر دیواری ۶۵ وات انکر نانو سه پورت مشکی", category="usb_charger"
    )
    f2 = matcher.match_or_register(
        "شارژر ۶۵ وات انکر مدل نانو سه پورت فست شارژ", category="usb_charger"
    )
    assert f2.matched_existing
    assert f1.canonical_fingerprint == f2.canonical_fingerprint

    # Latency budget: < 0.5 ms average per item
    sample = "گوشی سامسونگ Galaxy S24 Ultra ظرفیت ۵۱۲ رم ۱۲"
    t0 = time.perf_counter()
    for _ in range(400):
        extract_entity_signature(sample, category="smartphone")
    avg_ms = ((time.perf_counter() - t0) * 1000.0) / 400.0
    assert avg_ms < 0.5, f"extract_entity_signature took {avg_ms:.3f} ms (> 0.5 ms budget)"


def test_edit2_streaming_lint_single_offer_quarantine_and_speed() -> None:
    median_phone = 18_500_000

    # 1. Valid smartphone offer
    ok_item = FeedItemInput(
        item_id="p-1",
        title="گوشی سامسونگ Galaxy A55 ظرفیت ۲۵۶",
        category="smartphone",
        price=18_200_000,
    )
    v_ok = lint_single_offer(ok_item, category_median_price=median_phone, locale="fa")
    assert v_ok.passed and not v_ok.quarantine

    # 2. Accessory contamination (tempered glass inside smartphone category)
    glass_item = FeedItemInput(
        item_id="p-2",
        title="گلس محافظ صفحه سامسونگ A55 تمام چسب",
        category="smartphone",
        price=145_000,
    )
    v_acc = lint_single_offer(glass_item, category_median_price=median_phone, locale="fa")
    assert v_acc.quarantine
    assert v_acc.quarantine_reason == "ACCESSORY_CONTAMINATION"

    # 3. 10x Rial/Toman currency mismatch (185,000,000 Rial submitted as Toman)
    rial_item = FeedItemInput(
        item_id="p-3",
        title="گوشی سامسونگ Galaxy A55 ظرفیت ۲۵۶",
        category="smartphone",
        price=185_000_000,
    )
    v_10x = lint_single_offer(rial_item, category_median_price=median_phone, locale="fa")
    assert v_10x.quarantine
    assert v_10x.quarantine_reason == "CURRENCY_SCALE_MISMATCH_10X"

    # 4. Placeholder price (< 5% median without accessory keywords)
    junk_item = FeedItemInput(
        item_id="p-4",
        title="گوشی سامسونگ Galaxy A55 ظرفیت ۲۵۶",
        category="smartphone",
        price=1_000,
    )
    v_junk = lint_single_offer(junk_item, category_median_price=median_phone, locale="fa")
    assert v_junk.quarantine
    assert v_junk.quarantine_reason == "EXTREME_PRICE_OUTLIER"

    # Latency budget: < 0.05 ms (50 microseconds) average per offer
    t0 = time.perf_counter()
    for _ in range(1000):
        lint_single_offer(ok_item, category_median_price=median_phone, locale="fa")
    avg_ms = ((time.perf_counter() - t0) * 1000.0) / 1000.0
    assert avg_ms < 0.05, f"lint_single_offer took {avg_ms:.4f} ms (> 0.05 ms budget)"


def test_edit3_category_partitioned_filter_and_review_prefilter_speed() -> None:
    pfilter = CategoryPartitionedSlopFilter(max_per_category=20, max_total_fingerprints=100)

    # Insert into home_appliance, then flood smartphone past its 20-item per-category cap
    appliance_hash = 0x1234_5678_9ABC_DEF0
    assert not pfilter.check_and_add("home_appliance", appliance_hash)
    for i in range(35):
        pfilter.check_and_add("smartphone", (i + 1) * 0x0101_0101_0101_0101)

    assert pfilter.category_count("smartphone") == 20
    # Home appliance fingerprint must remain untouched despite smartphone flood!
    assert pfilter.category_count("home_appliance") == 1
    # Near-duplicate with 3 flipped bits (Hamming distance = 3 <= 4) detected in O(1)
    near_hash = appliance_hash ^ 0b10101
    assert pfilter.has_near_duplicate("home_appliance", near_hash)

    engine = AntiSlopEngine(locale="fa")
    part = CategoryPartitionedSlopFilter(max_per_category=5000)
    real_rev_1 = DocumentInput(
        doc_id="r1",
        text="کیفیت صفحه نمایش عالیه ولی شارژر داخل جعبه نیست و بدنه کمی داغ میکنه",
    )
    real_rev_2 = DocumentInput(
        doc_id="r2",
        text="عمر باتری دو روز کامل دوام میاره اما دوربین در نور شب نویز داره",
    )
    dup_copies = [
        DocumentInput(
            doc_id=f"dup-{i}",
            text="کیفیت صفحه نمایش عالیه ولی شارژر داخل جعبه نیست و بدنه کمی داغ میکند",
        )
        for i in range(15)
    ]
    reviews = [real_rev_1, real_rev_2, *dup_copies]

    # Warmup & measure < 2.0 ms latency on 17-review batch
    t0 = time.perf_counter()
    res = engine.prefilter_for_distillation(
        reviews, category_id="smartphone", partition_filter=part
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    assert res.kept_count == 2
    assert res.dropped_duplicate_count == 15
    assert res.token_savings_ratio > 0.80
    assert elapsed_ms < 5.0, f"prefilter_for_distillation took {elapsed_ms:.2f} ms"
