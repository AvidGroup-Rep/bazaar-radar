"""Unit & adversarial tests for Phase 1 (Spec-Veto ER) and Phase 2 (GS1/GTIN + OpenFacts)."""

from __future__ import annotations

import time

import httpx
import pytest

from bazaar_radar.connectors.open_facts import OpenFactsClient, to_evidence_claims
from bazaar_radar.normalizer.entity_matcher import (
    CanonicalEntityMatcher,
    compare_entities,
    extract_entity_signature,
)
from bazaar_radar.normalizer.gs1 import parse_gs1_digital_link, validate_gtin


def test_gs1_gtin_validation_valid_and_invalid() -> None:
    # Valid GTIN-13 (EAN-13), GTIN-12 (UPC-A), GTIN-8, and Persian digits
    assert validate_gtin("4006381333931").is_valid is True
    assert validate_gtin("4006381333931").gtin_type == "GTIN-13"
    assert validate_gtin("۰۳۶۰۰۰۲۹۱۴۵۲").is_valid is True
    assert validate_gtin("۰۳۶۰۰۰۲۹۱۴۵۲").gtin_type == "GTIN-12"
    assert validate_gtin("96385074").is_valid is True
    assert validate_gtin("96385074").gtin_type == "GTIN-8"

    # Invalid check digit & bad length & non-numeric
    bad_chk = validate_gtin("4006381333932")
    assert bad_chk.is_valid is False
    assert bad_chk.reason is not None and "check_digit_mismatch" in bad_chk.reason

    assert validate_gtin("12345").is_valid is False
    assert validate_gtin("400638133393X").is_valid is False


def test_gs1_digital_link_parsing() -> None:
    link = parse_gs1_digital_link(
        "https://id.gs1.org/01/4006381333931/10/LOT42/21/SER9988/17/271231"
    )
    assert link is not None
    assert link.gtin == "4006381333931"
    assert link.batch_lot == "LOT42"
    assert link.serial == "SER9988"
    assert link.expiry_yymmdd == "271231"

    # Reject invalid check digit in URI
    assert parse_gs1_digital_link("https://id.gs1.org/01/4006381333939") is None
    assert parse_gs1_digital_link("ftp://id.gs1.org/01/4006381333931") is None


def test_spec_veto_entity_resolution_blocks_cosmetic_and_pack_collisions() -> None:
    # Volume hard veto: 30ml vs 50ml MUST NEVER merge
    sig_30 = extract_entity_signature("سرم نیاسینامید اوردینری 30 میل", category="skincare")
    sig_50 = extract_entity_signature("سرم نیاسینامید اوردینری 50 میل", category="skincare")
    verdict_vol = compare_entities(sig_30, sig_50)
    assert verdict_vol.decision == "reject"
    assert verdict_vol.veto_reason == "spec_conflict:vol"
    assert verdict_vol.needs_llm_review is False

    # Cosmetic shade hard veto: shade 01 vs shade 02
    sig_s1 = extract_entity_signature("کرم پودر لورال اینفالیبل شماره 01", category="cosmetics")
    sig_s2 = extract_entity_signature("کرم پودر لورال اینفالیبل شماره 02", category="cosmetics")
    verdict_shade = compare_entities(sig_s1, sig_s2)
    assert verdict_shade.decision == "reject"
    assert verdict_shade.veto_reason == "spec_conflict:shade"

    # Pack count hard veto: 2-pack vs 4-pack
    sig_p2 = extract_entity_signature("Anker USB-C Cable 2-pack 1m", category="cable", locale="en")
    sig_p4 = extract_entity_signature("Anker USB-C Cable 4-pack 1m", category="cable", locale="en")
    verdict_pack = compare_entities(sig_p2, sig_p4)
    assert verdict_pack.decision == "reject"
    assert verdict_pack.veto_reason == "spec_conflict:pack"


def test_gtin_exact_blocking_and_borderline_routing() -> None:
    matcher = CanonicalEntityMatcher()
    r1 = matcher.match_or_register(
        "سرم ضدلک لاروش پوزای ۵۰ میل",
        category="skincare",
        gtin="4006381333931",
    )
    r2 = matcher.match_or_register(
        "La Roche-Posay Serum 50ml Official",
        category="skincare",
        gtin="4006381333931",
    )
    assert r1.matched_existing is False
    assert r2.matched_existing is True
    assert r2.match_strategy == "exact_gtin"
    assert r1.canonical_fingerprint == r2.canonical_fingerprint == "gtin:4006381333931"

    # Borderline routing when model codes partially overlap
    a = extract_entity_signature("Samsung Galaxy S24 Ultra 256GB", category="mobile", locale="en")
    b = extract_entity_signature("Samsung Galaxy S24 256GB", category="mobile", locale="en")
    verdict = compare_entities(a, b)
    assert verdict.decision == "ambiguous"
    assert verdict.needs_llm_review is True


@pytest.mark.asyncio
async def test_open_facts_client_mocked_and_cached() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        assert "4006381333931" in str(request.url)
        return httpx.Response(
            200,
            json={
                "status": 1,
                "product": {
                    "code": "4006381333931",
                    "product_name": "Hydrating Serum",
                    "brands": "La Roche-Posay",
                    "quantity": "50 ml",
                    "ingredients_text": "Aqua, Niacinamide, Glycerin",
                    "allergens_tags": ["en:fragrance"],
                    "categories_tags": ["en:serums"],
                },
            },
        )

    client = OpenFactsClient(transport=httpx.MockTransport(handler))
    p1 = await client.lookup_gtin("4006381333931", dataset="open_beauty_facts")
    p2 = await client.lookup_gtin("4006381333931", dataset="open_beauty_facts")
    assert p1 is not None and p2 is not None
    assert p1.brands == "La Roche-Posay"
    assert p1.quantity == "50 ml"
    assert calls == 1  # Second lookup served from bounded LRU cache

    claims = to_evidence_claims(p1)
    assert len(claims) == 4
    assert all(c.status == "verified_by_manufacturer" for c in claims)

    # Invalid GTIN returns None with zero network calls
    assert await client.lookup_gtin("123456") is None
    assert calls == 1


def test_entity_and_gs1_hot_path_latency() -> None:
    start = time.perf_counter()
    for _ in range(200):
        validate_gtin("4006381333931")
        extract_entity_signature("کرم آبرسان 50 میل شماره 02", category="cosmetics")
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    assert (elapsed_ms / 200.0) < 1.0
