"""Tests for Google 2026 Structured Data (ProductGroup, CategoryCode, priceValidUntil) & sync."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from bazaar_radar.evidence.fetcher import FetchedDocument, SafeFetcher
from bazaar_radar.linter.destination_check import (
    check_destination_truth,
    extract_jsonld_offers,
    extract_jsonld_products,
    extract_product_categories,
)
from bazaar_radar.linter.models import FeedItemInput


class _StubFetcher(SafeFetcher):
    def __init__(self, html: str) -> None:
        super().__init__()
        self._html = html

    async def fetch(self, url: str) -> FetchedDocument:
        return FetchedDocument(
            url=url,
            final_url=url,
            status_code=200,
            content_type="text/html",
            raw_html=self._html,
            extracted_text="",
            fetched_at=datetime.now(UTC),
        )


async def test_google_2026_product_group_category_code_and_expired_price_valid_until() -> None:
    html = """
    <html><head>
    <script type="application/ld+json">
    {
      "@context": "https://schema.org",
      "@type": "ProductGroup",
      "productGroupID": "anker-65w",
      "name": "Anker 65W GaN Charger",
      "category": [
        "Chargers",
        {
          "@type": "CategoryCode",
          "inCodeSet": "https://www.google.com/basepages/producttype/taxonomy-with-ids.en-US.txt",
          "codeValue": "267"
        }
      ],
      "hasVariant": [
        {
          "@type": "Product",
          "name": "Anker 65W Black",
          "offers": {
            "@type": "Offer",
            "price": "3900",
            "priceCurrency": "USD",
            "priceValidUntil": "2025-01-01",
            "availability": "https://schema.org/InStock"
          }
        }
      ]
    }
    </script>
    </head></html>
    """
    offers = extract_jsonld_offers(html)
    assert len(offers) == 1
    assert offers[0]["price"] == "3900"

    products = extract_jsonld_products(html)
    assert len(products) >= 1
    cats = extract_product_categories(products[0])
    assert "Chargers" in cats and "267" in cats

    item = FeedItemInput(
        item_id="chg-1",
        title="Anker 65W GaN Charger",
        category="charger",
        price=3900,
        url="https://store.example/anker-65w",
        attributes={"wattage_w": 65, "port_type": "usb_c"},
    )
    issues = await check_destination_truth(
        item,
        fetcher=_StubFetcher(html),
        locale="en",
        now=datetime(2026, 12, 9, 12, 0, tzinfo=UTC),
    )
    codes = {i.code for i in issues}
    assert "EXPIRED_PRICE_VALID_UNTIL" in codes


def test_google_schema_baseline_diff_helper() -> None:
    import importlib.util
    from pathlib import Path

    spec = importlib.util.spec_from_file_location(
        "sync_google_schemas",
        Path(__file__).resolve().parents[2] / "scripts" / "sync_google_schemas.py",
    )
    assert spec is not None and spec.loader is not None
    mod: Any = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    old = {
        "google_product_taxonomy": {"sha256": "aaa", "category_count": 5595},
        "schemaorg_properties": {"Product": ["name", "offers"]},
    }
    new = {
        "google_product_taxonomy": {"sha256": "bbb", "category_count": 5600},
        "schemaorg_properties": {"Product": ["category", "name", "offers"]},
    }
    diffs = mod.diff_baselines(old, new)
    assert len(diffs) == 2
    assert any("5600" in d for d in diffs)
    assert any("category" in d for d in diffs)


def test_currency_scale_100x_dollars_vs_cents_in_feed_and_single_offer() -> None:
    from bazaar_radar.linter.rules import lint_feed, lint_single_offer

    # Batch feed: 5 normal $49.99 items (4999 cents) + 1 item accidentally entered in dollars (50)
    # + 1 item accidentally multiplied by 100 (499900)
    items = [
        FeedItemInput(
            item_id=f"ok-{i}",
            title="Anker 65W USB-C Charger",
            category="charger",
            price=4999,
            attributes={"wattage_w": 65, "port_type": "usb_c"},
        )
        for i in range(5)
    ]
    items.append(
        FeedItemInput(
            item_id="err-dollars-as-cents",
            title="Anker 65W USB-C Charger",
            category="charger",
            price=50,
            attributes={"wattage_w": 65, "port_type": "usb_c"},
        )
    )
    items.append(
        FeedItemInput(
            item_id="err-100x-high",
            title="Anker 65W USB-C Charger",
            category="charger",
            price=499_900,
            attributes={"wattage_w": 65, "port_type": "usb_c"},
        )
    )

    report = lint_feed(items, locale="en")
    flagged = {i.item_id: i.code for i in report.issues}
    assert flagged["err-dollars-as-cents"] == "CURRENCY_SCALE_MISMATCH_100X"
    assert flagged["err-100x-high"] == "CURRENCY_SCALE_MISMATCH_100X"

    # Single-offer streaming gate
    v_low = lint_single_offer(items[-2], category_median_price=4999, locale="en")
    v_high = lint_single_offer(items[-1], category_median_price=4999, locale="en")
    assert v_low.quarantine and v_low.quarantine_reason == "CURRENCY_SCALE_MISMATCH_100X"
    assert v_high.quarantine and v_high.quarantine_reason == "CURRENCY_SCALE_MISMATCH_100X"
