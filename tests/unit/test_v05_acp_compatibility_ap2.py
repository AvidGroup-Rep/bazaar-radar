"""Unit & adversarial tests for Phase 4 (ACP Linter), Phase 6 (Compatibility), Phase 7 (AP2)."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import jsonschema
import pytest
import yaml

from bazaar_radar.evidence.prov_receipt import (
    create_purchase_mandate_draft,
    generate_ed25519_keypair,
    sign_decision_receipt,
    verify_purchase_mandate_draft,
)
from bazaar_radar.linter.acp_rules import export_acp_feed_record, lint_acp_item
from bazaar_radar.linter.models import FeedItemInput
from bazaar_radar.linter.rules import lint_feed
from bazaar_radar.models import NormalizedMoney
from bazaar_radar.normalizer.compatibility import check_compatibility


def test_openai_acp_feed_linter_and_exporter() -> None:
    bad_item = FeedItemInput(
        item_id="sku-1",
        title="A" * 165,  # > 150 chars
        category="usb_charger",
        price=39.99,
        currency="USD",
        url=None,
        attributes={
            "brand": "N/A",
            "seller_name": "Unknown",
            "gtin": "4006381333939",  # bad check digit
            "listing_has_variations": True,
            "group_id": "sku-1",  # must be distinct from item_id
            "variant_dict": "not-json",
        },
    )
    issues = lint_acp_item(bad_item)
    codes = {i.code for i in issues}
    assert "ACP_TITLE_TOO_LONG" in codes
    assert "ACP_PLACEHOLDER_VALUE" in codes
    assert "ACP_MISSING_REQUIRED_FIELD" in codes
    assert "ACP_INVALID_GTIN" in codes
    assert "ACP_INVALID_VARIANT_STRUCTURE" in codes

    good_item = FeedItemInput(
        item_id="sku-2-blk",
        title="Anker 65W GaN USB-C Charger Black",
        category="usb_charger",
        price=39.99,
        currency="USD",
        url="https://shop.example.com/p/anker-65w",
        attributes={
            "brand": "Anker",
            "seller_name": "Example Store",
            "image_url": "https://shop.example.com/img/anker-65w.jpg",
            "gtin": "4006381333931",
            "wattage": 65,
            "port_type": "USB-C",
            "listing_has_variations": True,
            "group_id": "grp-anker-65w",
            "variant_dict": {"color": "Black"},
        },
    )
    assert lint_acp_item(good_item) == []

    # Dual spec="both" via lint_feed
    report_both = lint_feed([bad_item, good_item], locale="en", spec="both")
    assert report_both.passed is False
    assert any(i.code == "ACP_TITLE_TOO_LONG" for i in report_both.issues)

    # Export ACP record omits nulls & keeps strict fields
    exported = export_acp_feed_record(good_item)
    assert exported["item_id"] == "sku-2-blk"
    assert exported["price"] == "39.99 USD"
    assert exported["availability"] == "in_stock"
    assert exported["group_id"] == "grp-anker-65w"
    assert exported["is_eligible_search"] is True


def test_compatibility_rules_schema_and_runtime() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    schema = json.loads(
        (repo_root / "locales" / "_schema" / "compatibility_rules.schema.json").read_text(
            encoding="utf-8"
        )
    )
    for loc in ("en", "fa"):
        doc = yaml.safe_load(
            (repo_root / "locales" / loc / "compatibility_rules.yaml").read_text(encoding="utf-8")
        )
        jsonschema.validate(instance=doc, schema=schema)

    # Electronics conflicts (EN)
    elec_findings = check_compatibility(
        ["Anker 65W USB-C Charger", "iPhone 15 Pro", "Lightning cable"],
        locale="en",
    )
    rule_ids = {f.rule_id for f in elec_findings}
    assert "elec_high_watt_needs_emarker" in rule_ids
    assert "elec_lightning_usbc_mismatch" in rule_ids
    assert "elec_flagship_no_adapter_in_box" in rule_ids

    # Skincare conflicts (FA)
    skin_findings = check_compatibility(
        ["سرم رتینول شب", "تونر اسید سالیسیلیک BHA"],
        locale="fa",
        user_constraints=["پوست چرب", "روغن نارگیل"],
    )
    skin_ids = {f.rule_id for f in skin_findings}
    assert "skin_retinol_aha_bha_conflict" in skin_ids
    assert "skin_oily_comedogenic_warning" in skin_ids


def test_ap2_purchase_mandate_draft_sign_verify_and_fail_closed() -> None:
    priv_b64, pub_b64 = generate_ed25519_keypair()
    now = datetime(2026, 12, 9, 12, 0, tzinfo=UTC)
    price = NormalizedMoney(
        amount_minor=2_500_000,
        currency="IRT",
        original_text="2.5 میلیون تومان",
        confidence=0.99,
    )
    receipt = sign_decision_receipt(
        receipt_id="rcpt-001",
        locale="fa",
        seller_key="store:demo_vendor",
        variant_id="var-65w-blk",
        price=price,
        claims=[],
        why_not=[],
        commercial_disclosure={"sponsored": False},
        checked_at=now,
        private_key_b64=priv_b64,
    )

    mandate = create_purchase_mandate_draft(
        receipt,
        mandate_id="mnd-001",
        max_price=price,
        expires_at=now + timedelta(hours=24),
        private_key_b64=priv_b64,
    )
    assert mandate.protocol_profile == "AP2-Mandate-Draft-v1"
    assert mandate.requires_human_approval is True

    # Valid verification before expiry
    ok, err = verify_purchase_mandate_draft(mandate, pub_b64, now=now + timedelta(hours=1))
    assert ok is True and err is None

    # Expired mandate fails closed
    ok_exp, err_exp = verify_purchase_mandate_draft(mandate, pub_b64, now=now + timedelta(hours=25))
    assert ok_exp is False and err_exp == "mandate_expired"

    # Tampered max_price fails closed
    tampered = mandate.model_copy(
        update={
            "max_price": price.model_copy(update={"amount_minor": 9_999_999}),
        }
    )
    ok_tamp, err_tamp = verify_purchase_mandate_draft(
        tampered, pub_b64, now=now + timedelta(hours=1)
    )
    assert ok_tamp is False and err_tamp == "invalid_signature"

    # Currency mismatch raises ValueError
    usd_price = NormalizedMoney(
        amount_minor=5000, currency="USD", original_text="$50", confidence=0.99
    )
    with pytest.raises(ValueError, match="currency"):
        create_purchase_mandate_draft(
            receipt,
            mandate_id="mnd-bad",
            max_price=usd_price,
            expires_at=now + timedelta(hours=1),
            private_key_b64=priv_b64,
        )


@pytest.mark.asyncio
async def test_mcp_checkout_link_optional_ap2_mandate_and_compatibility_tool() -> None:
    from mcp.types import CallToolResult

    from bazaar_radar.mcp_server.server import create_mcp_server
    from bazaar_radar.models import PurchaseMandateDraft

    priv_b64, pub_b64 = generate_ed25519_keypair()
    server = create_mcp_server(signing_key_b64=priv_b64)

    # 1. Invoke bazaar_create_checkout_link with include_ap2_mandate_draft=True
    raw_res = await server.call_tool(
        "bazaar_create_checkout_link",
        {
            "seller_key": "store:demo_vendor",
            "variant_id": "var-65w",
            "qty": 1,
            "include_ap2_mandate_draft": True,
            "max_price_minor": 4999,
            "currency": "USD",
            "mandate_ttl_hours": 12,
        },
    )
    assert isinstance(raw_res, CallToolResult)
    assert raw_res.is_error is False
    structured = raw_res.structured_content
    assert isinstance(structured, dict)
    assert structured["ap2_mandate_draft"] is not None

    mandate = PurchaseMandateDraft.model_validate(structured["ap2_mandate_draft"], strict=False)
    ok, err = verify_purchase_mandate_draft(mandate, pub_b64)
    assert ok is True and err is None

    # 2. Invoke bazaar_check_compatibility over MCP
    raw_compat = await server.call_tool(
        "bazaar_check_compatibility",
        {
            "texts": ["Retinol Night Serum", "Salicylic Acid BHA Toner"],
            "locale": "en",
        },
    )
    assert isinstance(raw_compat, CallToolResult)
    assert raw_compat.is_error is False
    compat_out = raw_compat.structured_content
    assert isinstance(compat_out, dict)
    assert compat_out["finding_count"] >= 1
    assert any(f["rule_id"] == "skin_retinol_aha_bha_conflict" for f in compat_out["findings"])
