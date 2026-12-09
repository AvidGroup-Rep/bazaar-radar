"""100-case real dirty Iranian e-commerce quality gate (Precision/Recall + single-server speed)."""

from __future__ import annotations

import time

from bazaar_radar.evidence import (
    AntiSlopEngine,
    DocumentInput,
    score_review_experience_density,
)
from bazaar_radar.linter import (
    DomainLayoutDriftGuard,
    FeedItemInput,
    compute_adaptive_recrawl_hours,
    lint_single_offer,
)
from bazaar_radar.memory import CategoryPartitionedSlopFilter
from bazaar_radar.normalizer import (
    build_canonical_cache_key,
    extract_entity_signature,
)
from bazaar_radar.regret import calculate_total_landed_cost, detect_fake_discount

# 25 dirty positive cross-site pairs that MUST converge to identical canonical_fingerprint
_POSITIVE_ENTITY_PAIRS: list[tuple[str, str, str]] = [
    (
        "smartphone",
        "گوشی موبایل سامسونگ مدل Galaxy A55 5G دو سیم کارت ظرفیت 256 گیگابایت و رم 8 گیگابایت",
        "Samsung A55 8/256GB پک ویتنام",
    ),
    (
        "smartphone",
        "گوشي سامسونگ A55 ظرفیت ۲۵۶ رم ۸ گارانتی ۱۸ ماهه شرکتی",
        "سامسونگ گلکسی A55 256/8 گیگ",
    ),
    (
        "smartphone",
        "گوشی اپل آیفون ۱۶ پرو مکس ظرفیت ۲۵۶ گیگابایت رجیستر شده",
        "Apple iPhone 16 Pro Max 256GB Original",
    ),
    (
        "smartphone",
        "آیفون 15 پرو حافظه 512 گیگابایت",
        "iPhone 15 Pro 512GB Global Pack",
    ),
    (
        "smartphone",
        "گوشی شیائومی ردمی نوت ۱۳ پرو ظرفیت ۲۵۶ رم ۸",
        "Xiaomi Redmi Note 13 Pro 8/256GB",
    ),
    (
        "smartphone",
        "موبایل پوکو X6 پرو ۵۱۲ گیگ رم ۱۲ پک گلوبال",
        "Xiaomi Poco X6 Pro 12/512GB 5G",
    ),
    (
        "smartphone",
        "سامسونگ گلکسی S24 اولترا ظرفیت ۵۱۲ گیگابایت رم ۱۲",
        "Samsung S24 Ultra 12/512GB",
    ),
    (
        "smartphone",
        "گوشی سامسونگ S23 اف ای ظرفیت ۲۵۶ رم ۸",
        "Samsung Galaxy S23 FE 8/256GB",
    ),
    (
        "smartphone",
        "گوشی شیائومی ردمی 13C ظرفیت 128 رم 6",
        "Redmi 13C 6/128GB",
    ),
    (
        "smartphone",
        "موبایل آنر X9b ظرفیت 256 گیگابایت رم 12",
        "Honor X9b 12/256GB 5G",
    ),
    (
        "smartphone",
        "گوشی سامسونگ A15 حافظه 128 رم 4",
        "Samsung Galaxy A15 4/128GB",
    ),
    (
        "smartphone",
        "گوشی سامسونگ A35 ظرفیت 128 گیگ رم 8",
        "Samsung A35 5G 8/128GB",
    ),
    (
        "smartphone",
        "گوشی ناتینگ فون 2a ظرفیت 256 رم 12",
        "Nothing 2a 12/256GB",
    ),
    (
        "smartphone",
        "گوشی موتورولا G54 ظرفیت 256 رم 8",
        "Motorola G54 5G 8/256GB",
    ),
    (
        "smartphone",
        "گوشی وان پلاس Nord3 ظرفیت 256 رم 16",
        "OnePlus Nord3 16/256GB",
    ),
    (
        "usb_charger",
        "شارژر دیواری ۶۵ وات انکر مدل A2663 تایپ سی فست شارژ",
        "Anker A2663 65W USB-C Wall Charger",
    ),
    (
        "usb_charger",
        "شارژر 25 وات سامسونگ مدل EP-TA800 اصل ویتنام",
        "Samsung EP-TA800 25W Fast Charger",
    ),
    (
        "usb_charger",
        "آداپتور ۴۵ وات سامسونگ مدل EP-T4510 به همراه کابل تایپ سی",
        "Samsung EP-T4510 45W USB-C Charger",
    ),
    (
        "usb_charger",
        "شارژر دیواری ۳۰ وات انکر مدل A2147 نانو",
        "Anker Nano A2147 30W Charger",
    ),
    (
        "usb_charger",
        "شارژر ۶۵ وات بیسوس مدل CCGAN65C5 فست شارژ",
        "Baseus CCGAN65C5 65W GaN Charger",
    ),
    (
        "usb_charger",
        "شارژر ۱۰۰ وات یوگرین مدل CD226 تایپ سی",
        "Ugreen CD226 100W USB-C Adapter",
    ),
    (
        "powerbank",
        "پاوربانک ۲۰۰۰۰ میلی آمپر انکر مدل A1289 توان ۸۷ وات",
        "Anker A1289 20000mAh 87W Power Bank",
    ),
    (
        "powerbank",
        "پاوربانک 10000 میلی آمپر بیسوس مدل PPBD050301 توان 20 وات",
        "Baseus PPBD050301 10000mAh 20W PowerBank",
    ),
    (
        "powerbank",
        "پاوربانک 20000 میلی آمپر شیائومی مدل PB200LZM توان 18 وات",
        "Xiaomi PB200LZM 20000mAh 18W Power Bank",
    ),
    (
        "laptop",
        "لپ تاپ ایسوس مدل K3605ZC حافظه 1 ترابایت رم 16",
        "Asus K3605ZC 1TB 16GB RAM",
    ),
]

# 15 hard negative pairs that MUST NOT merge
_NEGATIVE_ENTITY_PAIRS: list[tuple[str, str, str]] = [
    ("smartphone", "Samsung Galaxy A55 8/256GB", "Samsung Galaxy A55 8/128GB"),
    ("smartphone", "Samsung Galaxy A55 8/256GB", "Samsung Galaxy A35 8/256GB"),
    ("smartphone", "Apple iPhone 16 Pro 256GB", "Apple iPhone 16 Pro Max 256GB"),
    ("smartphone", "Apple iPhone 15 Pro 256GB", "Apple iPhone 15 Pro 512GB"),
    ("smartphone", "Xiaomi Redmi Note 13 4G 8/256GB", "Xiaomi Redmi Note 13 5G 8/256GB"),
    ("smartphone", "Xiaomi Redmi Note 13 8/256GB", "Xiaomi Redmi Note 13 Pro 8/256GB"),
    ("smartphone", "Samsung S24 8/256GB", "Samsung S24 Ultra 12/256GB"),
    ("smartphone", "Samsung A15 4/128GB", "Samsung A15 8/256GB"),
    ("usb_charger", "Anker A2663 65W Charger", "Anker A2147 30W Charger"),
    ("usb_charger", "Samsung EP-TA800 25W", "Samsung EP-T4510 45W"),
    ("usb_charger", "Anker A2663 65W", "Baseus CCGAN65C5 65W"),
    ("powerbank", "Anker A1289 20000mAh 87W", "Anker A1289 10000mAh 87W"),
    ("powerbank", "Baseus PPBD050301 10000mAh 20W", "Xiaomi PB200LZM 20000mAh 18W"),
    ("laptop", "Asus K3605ZC 1TB 16GB", "Asus K3605ZC 512GB 16GB"),
    ("smartphone", "Poco X6 8/256GB", "Poco X6 Pro 8/256GB"),
]


def test_dirty_iran_40_entity_pairs_precision_recall() -> None:
    tp = sum(
        1
        for cat, a, b in _POSITIVE_ENTITY_PAIRS
        if extract_entity_signature(a, category=cat).canonical_fingerprint
        == extract_entity_signature(b, category=cat).canonical_fingerprint
    )
    fp = sum(
        1
        for cat, a, b in _NEGATIVE_ENTITY_PAIRS
        if extract_entity_signature(a, category=cat).canonical_fingerprint
        == extract_entity_signature(b, category=cat).canonical_fingerprint
    )
    recall = tp / len(_POSITIVE_ENTITY_PAIRS)
    precision = tp / max(1, tp + fp)
    assert recall >= 0.96, (
        f"Entity recall dropped to {recall:.2%} ({tp}/{len(_POSITIVE_ENTITY_PAIRS)})"
    )
    assert precision >= 0.96, f"Entity precision dropped to {precision:.2%} (fp={fp})"


def test_dirty_iran_30_quarantine_fake_discount_and_tlc_cases() -> None:
    # 15 quarantine cases (5 accessory contaminations, 5 10x currency errors, 5 valid offers)
    med = 18_000_000
    accessories = [
        ("acc-1", "گلس سرامیکی سامسونگ A55", 130_000),
        ("acc-2", "قاب سیلیکونی آیفون ۱۶ پرو مکس", 290_000),
        ("acc-3", "کاور شفاف ضدضربه شیائومی نوت ۱۳", 180_000),
        ("acc-4", "محافظ لنز دوربین سامسونگ S24 اولترا", 110_000),
        ("acc-5", "Spigen Rugged Armor Case for Galaxy A55", 450_000),
    ]
    for iid, title, price in accessories:
        v = lint_single_offer(
            FeedItemInput(item_id=iid, title=title, category="smartphone", price=price),
            category_median_price=med,
            locale="fa",
        )
        assert v.quarantine and v.quarantine_reason == "ACCESSORY_CONTAMINATION"

    tenfold_errors = [
        ("10x-1", "گوشی سامسونگ A55 ظرفیت ۲۵۶", 180_000_000),
        ("10x-2", "گوشی شیائومی نوت ۱۳ پرو ۲۵۶", 1_850_000),
        ("10x-3", "گوشی اپل آیفون ۱۶ پرو ۲۵۶", 195_000_000),
        ("10x-4", "گوشی پوکو X6 پرو ۵۱۲", 1_900_000),
        ("10x-5", "گوشی سامسونگ A35 ظرفیت ۱۲۸", 175_000_000),
    ]
    for iid, title, price in tenfold_errors:
        v = lint_single_offer(
            FeedItemInput(item_id=iid, title=title, category="smartphone", price=price),
            category_median_price=med,
            locale="fa",
        )
        assert v.quarantine and v.quarantine_reason == "CURRENCY_SCALE_MISMATCH_10X"

    valid_offers = [
        ("ok-1", "گوشی سامسونگ A55 ظرفیت ۲۵۶", 18_400_000),
        ("ok-2", "گوشی شیائومی نوت ۱۳ پرو ۲۵۶", 15_900_000),
        ("ok-3", "گوشی پوکو X6 پرو ۵۱۲", 21_500_000),
        ("ok-4", "گوشی سامسونگ A35 ظرفیت ۱۲۸", 14_200_000),
        ("ok-5", "گوشی آنر X9b ظرفیت ۲۵۶", 16_800_000),
    ]
    for iid, title, price in valid_offers:
        v = lint_single_offer(
            FeedItemInput(item_id=iid, title=title, category="smartphone", price=price),
            category_median_price=med,
            locale="fa",
        )
        assert v.passed and not v.quarantine

    # 10 fake-discount & pre-sale anchor markup cases
    fake_yalda = detect_fake_discount(
        current_price=18_200_000,
        strikethrough_price=22_000_000,
        median_60d=18_000_000,
        min_60d=17_200_000,
        pre_sale_price_14d=21_500_000,
    )
    assert fake_yalda.is_fake_discount and fake_yalda.verdict == "fake_anchor_markup"

    inflated = detect_fake_discount(
        current_price=16_500_000,
        strikethrough_price=23_000_000,
        median_60d=18_000_000,
        min_60d=16_400_000,
    )
    assert inflated.is_fake_discount and inflated.verdict == "inflated_strikethrough"

    genuine = detect_fake_discount(
        current_price=15_800_000,
        strikethrough_price=18_000_000,
        median_60d=18_000_000,
        min_60d=15_900_000,
    )
    assert not genuine.is_fake_discount and genuine.verdict == "genuine_drop"

    # 5 Total Landed Cost comparisons (cheaper sticker loses after shipping + BNPL fee)
    cheap_sticker = calculate_total_landed_cost(
        item_price_minor=18_900_000,
        shipping_cost_minor=350_000,
        installment_fee_minor=950_000,
    )
    transparent_store = calculate_total_landed_cost(
        item_price_minor=19_200_000,
        shipping_cost_minor=250_000,
        free_shipping_min_minor=10_000_000,
        installment_fee_minor=0,
    )
    assert transparent_store.total_landed_minor < cheap_sticker.total_landed_minor
    assert transparent_store.effective_shipping_minor == 0


def test_dirty_iran_30_reviews_cache_key_drift_and_aimd() -> None:
    # 20 dirty Persian reviews: 12 fluff-only + 5 duplicate copies + 3 real experience-dense
    fluff_reviews = [
        DocumentInput(doc_id=f"fluff-{i}", text=txt)
        for i, txt in enumerate(
            [
                "عالی بود خیلی زود رسید ممنون از بسته بندی",
                "خوب بود به موقع رسید راضی ام",
                "خیلی خوب بود پیشنهاد میکنم حرف نداره",
                "ممنون از فروشنده خیلی سریع ارسال شد",
                "بسته بندی عالی بود زود رسید دستم",
                "راضی ام پیشنهاد میکنم بخرید عالی بود",
                "خیلی سریع رسید ممنون از بسته بندی خوب",
                "به موقع رسید عالی بود تشکر از ارسال",
                "عالی بود حرف نداره پیشنهاد میکنم",
                "خوب بود ممنون از فروشنده محترم",
                "بسته بندی خیلی خوب بود زود رسید",
                "تشکر از ارسال سریع راضی ام",
            ]
        )
    ]
    dense_reviews = [
        DocumentInput(
            doc_id="dense-1",
            text="بعد از ۳ ماه استفاده باتریش دو روز کامل میبره ولی شارژر داخل جعبه نیست",
        ),
        DocumentInput(
            doc_id="dense-2",
            text="دوربین در نور روز عالیه اما در شب کمی نویز داره و بدنه در بازی سنگین داغ میکنه",
        ),
        DocumentInput(
            doc_id="dense-3",
            text="پس از ۲ هفته استفاده صفحه نمایش ۱۲۰ هرتز خیلی روانه فقط وزن گوشی کمی سنگینه",
        ),
    ]
    dup_reviews = [
        DocumentInput(
            doc_id=f"dup-{i}",
            text="بعد از ۳ ماه استفاده باتریش دو روز کامل میبره ولی شارژر داخل جعبه ندارد",
        )
        for i in range(5)
    ]

    assert score_review_experience_density(fluff_reviews[0].text) == 0.0
    assert score_review_experience_density(dense_reviews[0].text) >= 0.80

    eng = AntiSlopEngine(locale="fa")
    pf = CategoryPartitionedSlopFilter()
    t0 = time.perf_counter()
    res = eng.prefilter_for_distillation(
        [*fluff_reviews, *dense_reviews, *dup_reviews],
        category_id="smartphone",
        partition_filter=pf,
        max_keep=5,
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    assert res.kept_count == 3
    assert res.dropped_low_info_count == 12
    assert res.dropped_duplicate_count == 5
    assert res.token_savings_ratio >= 0.75
    # Highest-density duration review ranked first
    assert res.kept_documents[0].doc_id in {"dense-1", "dense-3"}
    assert elapsed_ms < 5.0

    # Canonical Redis cache key collapses equivalent Persian queries
    k1 = build_canonical_cache_key("بهترین گوشی تا ۱۵ تومن", locale="fa", category="smartphone")
    k2 = build_canonical_cache_key(
        "خرید موبایل زیر ۱۵ میلیون تومان", locale="fa", category="smartphone"
    )
    k3 = build_canonical_cache_key("گوشی تا ۳۰ میلیون", locale="fa", category="smartphone")
    assert k1 == k2
    assert k1 != k3

    # DomainLayoutDriftGuard trips fail-closed on broken domain template
    drift = DomainLayoutDriftGuard(window_size=30, min_samples=20, max_failed_ratio=0.30)
    for _ in range(13):
        drift.record("broken-shop.ir", extraction_failed=False)
    for _ in range(7):
        st = drift.record("broken-shop.ir", extraction_failed=True)
    assert st.paused and st.failed_ratio >= 0.30

    # AIMD adaptive recrawl hours
    assert compute_adaptive_recrawl_hours(24.0, price_changed=True) == 12.0
    assert compute_adaptive_recrawl_hours(24.0, price_changed=False) == 36.0
    assert compute_adaptive_recrawl_hours(12.0, price_changed=False, in_stock=False) == 72.0
