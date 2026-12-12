"""Unit tests for v0.7.0 OpenFacts Layer-0: OpenProductsFacts, category routing & GTIN filters."""

from __future__ import annotations

import httpx

from bazaar_radar.connectors.open_facts import (
    OpenFactsClient,
    infer_open_facts_datasets,
    is_globally_routable_gtin,
)
from bazaar_radar.evidence.fetcher import SafeFetcher
from bazaar_radar.evidence.ssrf_guard import SSRFGuard
from bazaar_radar.linter.destination_check import check_destination_truth
from bazaar_radar.linter.models import FeedItemInput


def test_globally_routable_gtin_rejects_dummy_zeros_and_store_weight_prefixes() -> None:
    # Valid global EAN-13 & UPC-A
    assert is_globally_routable_gtin("4006381333931") == "4006381333931"
    assert is_globally_routable_gtin("036000291452") == "036000291452"

    # All-zeros dummy GTIN-13 passes Modulo-10 mathematically, but must be rejected for OpenFacts
    assert is_globally_routable_gtin("0000000000000") is None

    # EAN-13 starting with 20..29 (in-store variable weight scale barcode, valid check digit)
    # 200123456789 -> sum: (9+7+5+3+1+0)*3 + (8+6+4+2+0+2)*1 = 75 + 22 = 97 -> check digit 3
    assert is_globally_routable_gtin("2001234567893") is None


def test_infer_open_facts_datasets_bilingual_routing() -> None:
    assert infer_open_facts_datasets("skincare")[0] == "open_beauty_facts"
    assert infer_open_facts_datasets("مراقبت پوست و سرم")[0] == "open_beauty_facts"
    assert infer_open_facts_datasets("specialty_coffee")[0] == "open_food_facts"
    assert infer_open_facts_datasets("قهوه و شکلات")[0] == "open_food_facts"
    assert infer_open_facts_datasets("charger")[0] == "open_products_facts"
    assert infer_open_facts_datasets("شارژر دیواری")[0] == "open_products_facts"


async def test_open_products_facts_auto_lookup_and_brand_mismatch_lint() -> None:
    requested_hosts: list[str] = []

    def of_handler(request: httpx.Request) -> httpx.Response:
        requested_hosts.append(request.url.host)
        if request.url.host == "world.openproductsfacts.org":
            return httpx.Response(
                200,
                json={
                    "status": 1,
                    "product": {
                        "code": "4006381333931",
                        "product_name": "STABILO Boss Highlighter",
                        "brands": "STABILO",
                        "quantity": "1 pc",
                    },
                },
            )
        return httpx.Response(404)

    client = OpenFactsClient(transport=httpx.MockTransport(of_handler))

    # Restricted barcode triggers 0 network requests
    assert await client.lookup_gtin_auto("2001234567893", category="charger") is None
    assert requested_hosts == []

    # Electronics/general category routes directly to world.openproductsfacts.org first
    prod = await client.lookup_gtin_auto("4006381333931", category="stationery")
    assert prod is not None
    assert prod.source == "open_products_facts"
    assert prod.brands == "STABILO"
    assert requested_hosts == ["world.openproductsfacts.org"]

    # Feed item claiming fake brand on STABILO's GTIN triggers OPEN_FACTS_BRAND_MISMATCH
    guard = SSRFGuard(resolver=lambda host, port: ["93.184.216.34"])
    async with SafeFetcher(ssrf_guard=guard) as fetcher:
        item = FeedItemInput(
            item_id="gtin-spoof-1",
            title="Highlighter Pen",
            category="stationery",
            price=4.99,
            url=None,
            attributes={"gtin": "4006381333931", "brand": "FakeNoNameBrand"},
        )
        issues = await check_destination_truth(
            item,
            fetcher=fetcher,
            locale="en",
            open_facts_client=client,
        )
        assert [i.code for i in issues] == ["OPEN_FACTS_BRAND_MISMATCH"]
