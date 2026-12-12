"""Unit tests for v0.7.0 multi-format destination checks (Microdata, OpenGraph, spec parity)."""

from __future__ import annotations

import httpx

from bazaar_radar.evidence.fetcher import SafeFetcher
from bazaar_radar.evidence.ssrf_guard import SSRFGuard
from bazaar_radar.linter.destination_check import (
    check_destination_truth,
    extract_structured_page_data,
    format_structured_header,
)
from bazaar_radar.linter.models import FeedItemInput


def _public_guard() -> SSRFGuard:
    return SSRFGuard(resolver=lambda host, port: ["93.184.216.34"])


async def test_microdata_only_page_detects_price_drift_oos_and_spec_mismatch() -> None:
    microdata_html = """
    <html><body>
      <div itemscope itemtype="https://schema.org/Product">
        <h1 itemprop="name">Anker USB-C Charger</h1>
        <span itemprop="brand">Anker</span>
        <meta itemprop="gtin13" content="4006381333931" />
        <div itemprop="additionalProperty" itemscope itemtype="https://schema.org/PropertyValue">
          <span itemprop="name">Wattage</span>:
          <span itemprop="value">30</span> <span itemprop="unitText">W</span>
        </div>
        <div itemprop="offers" itemscope itemtype="https://schema.org/Offer">
          <meta itemprop="price" content="54.99" />
          <meta itemprop="priceCurrency" content="USD" />
          <link itemprop="availability" href="https://schema.org/OutOfStock" />
        </div>
      </div>
    </body></html>
    """

    structured = extract_structured_page_data(microdata_html)
    assert structured.brands == ["Anker"]
    assert structured.gtins == ["4006381333931"]
    assert structured.additional_properties["wattage"] == "30 W"
    header = format_structured_header(structured)
    assert header.startswith("[Structured Product Data]")
    assert "wattage: 30 W" in header

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(200, text=microdata_html, headers={"content-type": "text/html"})

    async with SafeFetcher(
        ssrf_guard=_public_guard(),
        per_domain_min_interval_s=0.0,
        transport=httpx.MockTransport(handler),
    ) as fetcher:
        item = FeedItemInput(
            item_id="md-1",
            title="Anker 65W USB-C Charger",
            category="charger",
            price=39.99,
            in_stock=True,
            url="https://microdata-shop.example/p/anker",
            attributes={"wattage_w": 65, "port_type": "usb_c"},
        )
        issues = await check_destination_truth(item, fetcher=fetcher, locale="en")
        codes = {i.code for i in issues}
        assert "DESTINATION_PRICE_DRIFT" in codes
        assert "OUT_OF_STOCK_MISMATCH" in codes
        assert "DESTINATION_SPEC_MISMATCH" in codes


async def test_opengraph_only_persian_store_and_graceful_404_and_robots_batch() -> None:
    og_html = """
    <html><head>
      <meta property="og:title" content="شارژر دیواری انکر" />
      <meta property="product:brand" content="Anker" />
      <meta property="product:price:amount" content="2450000" />
      <meta property="product:price:currency" content="IRT" />
      <meta property="product:availability" content="out of stock" />
    </head><body></body></html>
    """

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            if request.url.host == "blocked.example":
                return httpx.Response(200, text="User-agent: *\nDisallow: /\n")
            return httpx.Response(404)
        if request.url.path == "/dead-link":
            return httpx.Response(404, text="Not Found")
        return httpx.Response(200, text=og_html, headers={"content-type": "text/html"})

    async with SafeFetcher(
        ssrf_guard=_public_guard(),
        per_domain_min_interval_s=0.0,
        transport=httpx.MockTransport(handler),
    ) as fetcher:
        og_item = FeedItemInput(
            item_id="fa-og-1",
            title="شارژر ۶۵ وات انکر",
            category="charger",
            price=1_850_000,
            in_stock=True,
            url="https://og-shop.example/product/1",
            attributes={"wattage_w": 65, "port_type": "usb_c"},
        )
        dead_item = FeedItemInput(
            item_id="fa-404",
            title="شارژر سامسونگ",
            category="charger",
            price=1_200_000,
            in_stock=True,
            url="https://og-shop.example/dead-link",
            attributes={"wattage_w": 45, "port_type": "usb_c"},
        )
        blocked_item = FeedItemInput(
            item_id="fa-robots",
            title="شارژر شیائومی",
            category="charger",
            price=950_000,
            in_stock=True,
            url="https://blocked.example/secret-product",
            attributes={"wattage_w": 33, "port_type": "usb_c"},
        )

        og_issues = await check_destination_truth(og_item, fetcher=fetcher, locale="fa")
        dead_issues = await check_destination_truth(dead_item, fetcher=fetcher, locale="fa")
        blocked_issues = await check_destination_truth(blocked_item, fetcher=fetcher, locale="fa")

        assert {i.code for i in og_issues} == {"DESTINATION_PRICE_DRIFT", "OUT_OF_STOCK_MISMATCH"}
        assert {i.code for i in dead_issues} == {"DESTINATION_HTTP_ERROR"}
        assert {i.code for i in blocked_issues} == {"DESTINATION_FETCH_SKIPPED"}
