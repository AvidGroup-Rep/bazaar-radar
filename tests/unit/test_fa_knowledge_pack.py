"""Tests for enriched public Persian knowledge pack, brand aliases, and Open-Core overlays."""

from __future__ import annotations

import re
import time
from pathlib import Path

from bazaar_radar.linter.models import FeedItemInput
from bazaar_radar.linter.rules import lint_feed, lint_single_offer
from bazaar_radar.normalizer import (
    clear_locale_overlays,
    extract_entity_signature,
    load_locale,
    normalize_query,
    register_locale_overlay,
    resolve_category_spec,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_public_fa_pack_breadth_and_zero_private_leaks() -> None:
    pack = load_locale("fa")
    # 6 core retail domains covered by >= 40 clean standard archetypes
    assert len(pack.category_specs) >= 40
    for core_cat in (
        "charger",
        "power_bank",
        "smartphone",
        "wireless_earbuds",
        "sunscreen",
        "footwear",
        "engine_oil_fluid",
    ):
        assert core_cat in pack.category_specs

    assert len(pack.synonyms) >= 250
    assert len(pack.brand_aliases) >= 180
    assert len(pack.slop_patterns["promotional_phrases"]) >= 25
    assert len(pack.slop_patterns["caveat_signals"]) >= 30

    # Strict Open-Core boundary: zero proprietary module coupling or internal domains in locales/
    leak_re = re.compile(
        r"commerce_brain|private_plugins|internal_marketplace_db|\.internal", re.IGNORECASE
    )
    for file_path in (REPO_ROOT / "locales").rglob("*"):
        if file_path.is_file():
            content = file_path.read_text(encoding="utf-8")
            assert not leak_re.search(content), f"Private leak detected in {file_path}"


def test_brand_aliases_normalize_persian_and_typos_deterministically() -> None:
    sig1 = extract_entity_signature("ضدآفتاب لاروش پوزه 50 میل مدل Anthelios", category="sunscreen")
    sig2 = extract_entity_signature(
        "کرم ضد آفتاب لاروش پوزای مدل Anthelios 50ml", category="sunscreen"
    )
    assert sig1.brand == "la_roche_posay"
    assert sig2.brand == "la_roche_posay"

    sig_typo = extract_entity_signature("گوشی شیامی ردمی نوت 13 پرو 256 گیگ", category="smartphone")
    assert sig_typo.brand == "xiaomi"


def test_runtime_locale_overlay_resolves_taxonomy_in_linter_and_matcher() -> None:
    try:
        register_locale_overlay(
            "fa",
            synonyms={"عبارت تست اختصاصی": "custom_overlay_term"},
            brand_aliases={"برند اختصاصی تست": "custom_private_brand"},
            category_taxonomy={
                "anti-acne-cream": {
                    "name": "کرم ضد جوش",
                    "parent": "beauty-personal-care",
                    "archetype": "skincare_cream_serum",
                }
            },
        )
        pack = load_locale("fa")
        resolved = resolve_category_spec(pack, "anti-acne-cream")
        assert resolved is not None
        assert resolved[0] == "skincare_cream_serum"

        # Localized Persian name lookup also works in O(1)
        resolved_fa = resolve_category_spec(pack, "کرم ضد جوش")
        assert resolved_fa is not None and resolved_fa[0] == "skincare_cream_serum"

        # Linter inherits required_specs (volume_ml, skin_type) for the overlay leaf
        report = lint_feed(
            [
                FeedItemInput(
                    item_id="sk-1",
                    title="کرم ضد جوش آبرسانی قوی",
                    category="anti-acne-cream",
                    price=450_000,
                    attributes={},
                )
            ],
            locale="fa",
        )
        codes = {i.code for i in report.issues}
        assert "MISSING_REQUIRED_SPEC" in codes
        assert "VAGUE_CLAIM_WITHOUT_SPEC" in codes

        verdict = lint_single_offer(
            FeedItemInput(
                item_id="sk-2",
                title="کرم ضد جوش تست",
                category="anti-acne-cream",
                price=450_000,
                attributes={"volume_ml": 50, "skin_type": "oily"},
            ),
            locale="fa",
            check_specs=True,
        )
        assert verdict.passed is True

        # Overlay brand & synonym work immediately
        assert extract_entity_signature("سرم برند اختصاصی تست 50ml").brand == "custom_private_brand"
        nq = normalize_query("خرید عبارت تست اختصاصی تا ۲ میل تومن", locale="fa")
        assert "custom_overlay_term" in nq.canonical_terms
        assert nq.extracted_money is not None
        assert nq.extracted_money.amount_minor == 2_000_000
    finally:
        clear_locale_overlays()


def test_enriched_fa_normalizer_stays_under_2ms() -> None:
    normalize_query("ضدآفتاب بی رنگ لاروش پوزای تا ۲.۵ میل تومن", locale="fa")
    samples: list[float] = []
    for _ in range(50):
        t0 = time.perf_counter()
        res = normalize_query(
            "سرخ کن بدون روغن فیلیپس و شارژر گان تایپ سی تا ۶ میلیون تومانی", locale="fa"
        )
        samples.append((time.perf_counter() - t0) * 1000.0)
        assert "air_fryer" in res.canonical_terms
        assert "gan_charger" in res.canonical_terms
    samples.sort()
    p95 = samples[int(0.95 * len(samples))]
    assert p95 < 2.0
