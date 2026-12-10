"""Comprehensive unit, adversarial & latency tests for v0.6.0 SEO & GEO toolkit."""

from __future__ import annotations

import time
from datetime import UTC, datetime

import pytest
from mcp.types import CallToolResult

from bazaar_radar.evidence.fetcher import FetchedDocument, SafeFetcher
from bazaar_radar.linter.destination_check import check_destination_truth
from bazaar_radar.linter.models import FeedItemInput
from bazaar_radar.mcp_server.server import create_mcp_server
from bazaar_radar.seo import (
    CatalogPageInput,
    audit_faceted_urls,
    audit_oos_lifecycle,
    audit_robots_txt,
    detect_cannibalization,
    generate_llms_txt,
    recommend_robots_policy,
    score_page_geo_readiness,
    validate_llms_txt,
)


def test_ai_crawler_governance_distinguishes_shopping_from_training() -> None:
    robots = """
    User-agent: GPTBot
    Disallow: /

    User-agent: Google-Extended
    Disallow: /

    User-agent: OAI-SearchBot
    Disallow: /
    """
    report = audit_robots_txt(robots)
    assert "OAI-SearchBot" in report.blocked_search_bots
    assert "Googlebot" not in report.blocked_search_bots
    assert "GPTBot" not in report.allowed_training_bots
    assert "Google-Extended" not in report.allowed_training_bots
    assert len(report.warnings) >= 1

    # Recommended policy allows all shopping bots and blocks all training-only bots
    rec = recommend_robots_policy(sitemap_url="https://shop.example.com/sitemap.xml")
    rec_report = audit_robots_txt(rec)
    assert rec_report.blocked_search_bots == []
    assert rec_report.allowed_training_bots == []


def test_faceted_navigation_bloat_and_cannibalization_and_oos() -> None:
    urls = [
        "https://shop.example.com/chargers",
        "https://shop.example.com/chargers?sort=price_asc&utm_source=ig",
        "https://shop.example.com/chargers?color=black&size=small&brand=anker&price=50",
    ]
    facet_rep = audit_faceted_urls(urls, max_indexable_filters=2)
    assert facet_rep.total_urls == 3
    assert facet_rep.flagged_urls == 2
    codes = {f.code for f in facet_rep.findings}
    assert "CRAWL_TRAP_PARAMETER" in codes
    assert "MULTI_FACET_INDEX_BLOAT" in codes

    # Cannibalization via Spec-Veto ER (same SKU merges, different volume does NOT!)
    pages = [
        CatalogPageInput(
            url="https://shop.example.com/p/ordinary-niacinamide-30ml",
            title="سرم نیاسینامید اوردینری 30 میل",
            category="skincare",
            has_backlinks=True,
        ),
        CatalogPageInput(
            url="https://shop.example.com/promo/ordinary-niacinamide-30ml-sale",
            title="سرم نیاسینامید اوردینری 30 میل تخفیف",
            category="skincare",
            has_backlinks=False,
        ),
        CatalogPageInput(
            url="https://shop.example.com/p/ordinary-niacinamide-50ml",
            title="سرم نیاسینامید اوردینری 50 میل",
            category="skincare",
        ),
    ]
    clusters = detect_cannibalization(pages, locale="fa")
    assert len(clusters) == 1
    assert clusters[0].suggested_canonical == "https://shop.example.com/p/ordinary-niacinamide-30ml"
    assert len(clusters[0].competing_urls) == 2

    # Out-of-stock lifecycle equity & schema mismatch checks
    oos_pages = [
        CatalogPageInput(
            url="https://shop.example.com/p/old-charger",
            title="Anker 65W",
            in_stock=False,
            http_status=404,
            has_backlinks=True,
        ),
        CatalogPageInput(
            url="https://shop.example.com/p/temp-oos",
            title="Anker 100W",
            in_stock=False,
            http_status=200,
            schema_availability="https://schema.org/InStock",
            has_similar_alternatives=False,
        ),
        CatalogPageInput(
            url="https://shop.example.com/p/bad-redir",
            title="Anker 30W",
            in_stock=False,
            http_status=301,
            redirect_target="https://shop.example.com/",
        ),
    ]
    oos_findings = audit_oos_lifecycle(oos_pages)
    oos_codes = {f.code for f in oos_findings}
    assert "OOS_HARD_404_EQUITY_LOSS" in oos_codes
    assert "OOS_SCHEMA_FEED_MISMATCH" in oos_codes
    assert "OOS_MISSING_SIMILAR_ALTERNATIVES" in oos_codes
    assert "OOS_GENERIC_REDIRECT_SOFT_404" in oos_codes


def test_geo_readiness_scorer_and_llms_txt_roundtrip() -> None:
    rich_html = """
    <html><head>
    <script type="application/ld+json">
    {
      "@context": "https://schema.org",
      "@type": "ProductGroup",
      "name": "Anker 65W GaN Charger",
      "offers": {
        "@type": "Offer",
        "price": "39.99",
        "hasMerchantReturnPolicy": {"@type": "MerchantReturnPolicy"},
        "shippingDetails": {"@type": "OfferShippingDetails"}
      }
    }
    </script></head><body>
    <p>Anker Nano II 65W USB-C GaN charger delivers 65W PD output and weighs 112g.</p>
    <table><tr><th>Wattage</th><td>65W</td></tr></table>
    </body></html>
    """
    rep_good = score_page_geo_readiness(
        rich_html,
        product_highlights=["65W GaN USB-C PD fast charging", "Compact 112g foldable plug"],
    )
    assert rep_good.score == 100
    assert rep_good.missing_signals == []

    rep_thin = score_page_geo_readiness("<html><body><p>Best product ever!</p></body></html>")
    assert rep_thin.score == 0
    assert len(rep_thin.missing_signals) == 5

    # Generate & validate /llms.txt
    llms = generate_llms_txt(
        store_name="Example Electronics",
        store_summary="Certified USB-C chargers and accessories with 18-month warranty.",
        base_url="https://shop.example.com",
        categories=[("USB-C Chargers", "https://shop.example.com/c/chargers")],
        policy_links=[("Returns", "https://shop.example.com/returns")],
    )
    val = validate_llms_txt(llms)
    assert val.valid is True
    assert val.link_count == 4
    assert val.has_h1_title is True
    assert val.has_summary_blockquote is True


@pytest.mark.asyncio
async def test_destination_policy_parity_and_mcp_seo_geo_tool() -> None:
    class _StubFetcher(SafeFetcher):
        async def fetch(self, url: str) -> FetchedDocument:
            html = (
                '<script type="application/ld+json">'
                '{"@type":"Product","offers":{"@type":"Offer","price":"39.99",'
                '"availability":"https://schema.org/InStock"}}'
                "</script>"
            )
            return FetchedDocument(
                requested_url=url,
                final_url=url,
                status_code=200,
                content_type="text/html",
                raw_html=html,
                extracted_text="",
                fetched_at=datetime.now(UTC),
            )

    item = FeedItemInput(
        item_id="sku-1",
        title="Anker 65W",
        category="usb_charger",
        price=39.99,
        currency="USD",
        url="https://shop.example.com/p/anker-65w",
        attributes={"gtin": "4006381333931"},
    )
    issues = await check_destination_truth(
        item, fetcher=_StubFetcher(), check_policies=True
    )
    codes = {i.code for i in issues}
    assert "MISSING_RETURN_POLICY_SCHEMA" in codes
    assert "MISSING_SHIPPING_DETAILS_SCHEMA" in codes
    assert "DESTINATION_GTIN_PARITY_MISMATCH" in codes

    # Live MCP tool invocation: bazaar_audit_seo_geo
    server = create_mcp_server()
    res = await server.call_tool(
        "bazaar_audit_seo_geo",
        {
            "robots_txt": "User-agent: OAI-SearchBot\nDisallow: /\n",
            "urls": ["https://shop.example.com/c?sort=asc"],
        },
    )
    assert isinstance(res, CallToolResult)
    assert res.is_error is False
    out = res.structured_content
    assert isinstance(out, dict)
    assert "OAI-SearchBot" in out["crawler_governance"]["blocked_search_bots"]
    assert out["facet_audit"]["flagged_urls"] == 1


def test_seo_geo_hot_path_latency() -> None:
    robots = recommend_robots_policy()
    urls = ["https://shop.example.com/c?color=red&size=m&brand=x&sort=asc"]
    start = time.perf_counter()
    for _ in range(200):
        audit_robots_txt(robots)
        audit_faceted_urls(urls)
        score_page_geo_readiness("<p>65W 112g charger</p><table><tr><td>65W</td></tr></table>")
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    assert (elapsed_ms / 200.0) < 0.5


@pytest.mark.asyncio
async def test_llms_txt_ci_link_checker_brand_parity_and_mcp_catalog_pages() -> None:
    import httpx

    from bazaar_radar.seo import check_llms_txt_links

    def _handler(req: httpx.Request) -> httpx.Response:
        if str(req.url).endswith("/broken"):
            return httpx.Response(404)
        return httpx.Response(200)

    llms_doc = (
        "# Demo Store\n\n> Summary\n\n"
        "- [Good](https://shop.example.com/ok)\n"
        "- [Dead](https://shop.example.com/broken)\n"
    )
    broken = await check_llms_txt_links(llms_doc, transport=httpx.MockTransport(_handler))
    assert broken == [("https://shop.example.com/broken", 404)]

    # Verify brand parity + invalid product_highlight in destination_check
    class _BrandStubFetcher(SafeFetcher):
        async def fetch(self, url: str) -> FetchedDocument:
            html = (
                '<script type="application/ld+json">'
                '{"@type":"Product","offers":{"@type":"Offer","price":"39.99",'
                '"hasMerchantReturnPolicy":{"@type":"MerchantReturnPolicy"},'
                '"shippingDetails":{"@type":"OfferShippingDetails"}}}'
                "</script>"
            )
            return FetchedDocument(
                requested_url=url,
                final_url=url,
                status_code=200,
                content_type="text/html",
                raw_html=html,
                extracted_text="",
                fetched_at=datetime.now(UTC),
            )

    item = FeedItemInput(
        item_id="sku-brand-1",
        title="Anker 65W",
        category="usb_charger",
        price=39.99,
        currency="USD",
        url="https://shop.example.com/p/anker-65w",
        attributes={"brand": "Anker", "product_highlight": ["Only one bullet"]},
    )
    issues = await check_destination_truth(
        item, fetcher=_BrandStubFetcher(), check_policies=True
    )
    codes = {i.code for i in issues}
    assert "DESTINATION_BRAND_PARITY_MISMATCH" in codes
    assert "INVALID_PRODUCT_HIGHLIGHTS" in codes

    # Verify catalog_pages cannibalization + OOS via bazaar_audit_seo_geo MCP tool
    server = create_mcp_server()
    res = await server.call_tool(
        "bazaar_audit_seo_geo",
        {
            "locale": "en",
            "catalog_pages": [
                {
                    "url": "https://shop.example.com/p/anker-65w",
                    "title": "Anker 65W USB-C Charger",
                    "category": "usb_charger",
                    "has_backlinks": True,
                },
                {
                    "url": "https://shop.example.com/sale/anker-65w-promo",
                    "title": "Anker 65W USB-C Charger Sale",
                    "category": "usb_charger",
                    "in_stock": False,
                    "http_status": 404,
                    "has_backlinks": True,
                },
            ],
        },
    )
    assert isinstance(res, CallToolResult)
    assert res.is_error is False
    out = res.structured_content
    assert isinstance(out, dict)
    assert len(out["cannibalization"]) == 1
    assert any(f["code"] == "OOS_HARD_404_EQUITY_LOSS" for f in out["oos_lifecycle"])
