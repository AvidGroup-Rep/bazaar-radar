"""Unit tests for deterministic Merchant Feed Linter and JIT destination truth check."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx

from bazaar_radar.evidence.fetcher import SafeFetcher
from bazaar_radar.evidence.ssrf_guard import SSRFGuard
from bazaar_radar.linter.destination_check import check_destination_truth
from bazaar_radar.linter.models import FeedItemInput
from bazaar_radar.linter.rules import lint_feed

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"


def test_lint_persian_fixture_detects_10x_missing_spec_and_vague_claim() -> None:
    raw = json.loads((FIXTURES_DIR / "sample_feed_fa.json").read_text(encoding="utf-8"))
    items = [FeedItemInput.model_validate(row, strict=False) for row in raw["items"]]
    report = lint_feed(items, locale="fa")

    assert report.passed is False
    codes = {(i.item_id, i.code) for i in report.issues}
    assert ("fa-chg-2", "CURRENCY_SCALE_MISMATCH_10X") in codes
    assert ("fa-chg-2", "MISSING_REQUIRED_SPEC") in codes
    assert ("fa-chg-2", "VAGUE_CLAIM_WITHOUT_SPEC") in codes


def test_lint_flags_stale_price_observation() -> None:
    now = datetime(2026, 6, 10, 12, 0, tzinfo=UTC)
    item = FeedItemInput(
        item_id="stale-1",
        title="Anker 65W USB-C Charger",
        category="charger",
        price=3900,
        attributes={"wattage_w": 65, "port_type": "usb_c"},
        observed_at=now - timedelta(hours=30),
    )
    report = lint_feed([item], locale="en", max_price_age_hours=24, now=now)
    assert report.passed is True  # stale price is a warning
    assert any(i.code == "STALE_PRICE_OBSERVATION" for i in report.issues)


async def test_destination_truth_check_detects_price_drift_and_oos() -> None:
    html = """
    <html><head>
      <script type="application/ld+json">
      {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": "Anker 65W Charger",
        "offers": {
          "@type": "Offer",
          "price": "49.99",
          "priceCurrency": "USD",
          "availability": "https://schema.org/OutOfStock"
        }
      }
      </script>
    </head><body>Product page</body></html>
    """

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(200, text=html, headers={"content-type": "text/html"})

    guard = SSRFGuard(resolver=lambda host, port: ["93.184.216.34"])
    fetcher = SafeFetcher(
        ssrf_guard=guard,
        per_domain_min_interval_s=0.0,
        transport=httpx.MockTransport(handler),
    )
    item = FeedItemInput(
        item_id="jit-1",
        title="Anker 65W Charger",
        category="charger",
        price=39.00,
        in_stock=True,
        url="https://shop.example/anker-65w",
        attributes={"wattage_w": 65, "port_type": "usb_c"},
    )
    issues = await check_destination_truth(item, fetcher=fetcher, locale="en")
    codes = {i.code for i in issues}
    assert "DESTINATION_PRICE_DRIFT" in codes
    assert "OUT_OF_STOCK_MISMATCH" in codes


def test_lint_rejects_boolean_for_numeric_spec() -> None:
    """In Python bool subclasses int; numeric specs MUST reject True/False explicitly."""
    item = FeedItemInput(
        item_id="bool-1",
        title="65W USB-C Charger",
        category="charger",
        price=3900,
        attributes={"wattage_w": True, "port_type": "usb_c"},
    )
    report = lint_feed([item], locale="en")
    assert report.passed is False
    assert any(
        i.code == "INVALID_SPEC_TYPE" and i.field == "attributes.wattage_w"
        for i in report.issues
    )
