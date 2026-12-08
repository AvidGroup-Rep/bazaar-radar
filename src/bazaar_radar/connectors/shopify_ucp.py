"""Official Shopify UCP connector (GET /.well-known/ucp + POST /api/ucp/mcp)."""

from __future__ import annotations

from typing import Any

import httpx

from bazaar_radar.connectors.http_json import request_json_safe, sanitize_untrusted_text
from bazaar_radar.errors import BazaarRadarError, make_problem
from bazaar_radar.evidence.ssrf_guard import SSRFGuard
from bazaar_radar.models import NormalizedMoney


class ShopifyUcpCatalogAdapter:
    """Implements `ICatalogProvider` over Shopify's official UCP-over-MCP endpoints."""

    def __init__(
        self,
        base_url: str,
        *,
        marketplace_id: str = "shopify",
        timeout_s: float = 8.0,
        ssrf: SSRFGuard | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._marketplace_id = marketplace_id
        self._timeout_s = timeout_s
        self._ssrf = ssrf or SSRFGuard()
        self._transport = transport

    @property
    def marketplace_id(self) -> str:
        return self._marketplace_id

    async def discover_ucp(self) -> dict[str, Any]:
        manifest = await request_json_safe(
            f"{self._base_url}/.well-known/ucp",
            ssrf=self._ssrf,
            method="GET",
            timeout_s=self._timeout_s,
            transport=self._transport,
        )
        if not manifest.get("ucp_version"):
            raise BazaarRadarError(
                make_problem(
                    error_code="shopify_invalid_ucp_manifest",
                    title="Invalid UCP manifest",
                    status=502,
                    detail="Target store did not return a valid ucp_version in /.well-known/ucp.",
                    next_step="Verify the store exposes a standards-compliant /.well-known/ucp.",
                )
            )
        return manifest

    async def search_offers(
        self,
        normalized_query: str,
        max_price: NormalizedMoney | None,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        await self.discover_ucp()
        rpc = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": "search_shop_catalog",
                "arguments": {"query": normalized_query, "limit": limit},
                "_meta": {"ucp": {"agent": "bazaar-radar/2.1"}},
            },
        }
        res = await request_json_safe(
            f"{self._base_url}/api/ucp/mcp",
            ssrf=self._ssrf,
            payload=rpc,
            headers={"UCP-Agent": "bazaar-radar/2.1"},
            timeout_s=self._timeout_s,
            transport=self._transport,
        )
        raw_items = (res.get("result") or {}).get("offers") or []
        offers: list[dict[str, Any]] = []
        for it in raw_items:
            if not isinstance(it, dict):
                continue
            price = int(it.get("price_minor") or 0)
            if max_price is not None and price > max_price.amount_minor:
                continue
            offers.append(
                {
                    "seller_key": f"shopify:{self._marketplace_id}",
                    "variant_id": str(it.get("variant_id") or ""),
                    "title": sanitize_untrusted_text(str(it.get("title") or ""), 200),
                    "price_minor": price,
                    "currency": str(it.get("currency") or "USD"),
                    "in_stock": bool(it.get("in_stock", True)),
                    "source_uri": str(it.get("url") or ""),
                }
            )
        return offers[:limit]

    async def get_live_offer(self, seller_key: str, variant_id: str) -> dict[str, Any] | None:
        rpc = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "get_product_variant",
                "arguments": {"variant_id": variant_id},
                "_meta": {"ucp": {"agent": "bazaar-radar/2.1"}},
            },
        }
        res = await request_json_safe(
            f"{self._base_url}/api/ucp/mcp",
            ssrf=self._ssrf,
            payload=rpc,
            headers={"UCP-Agent": "bazaar-radar/2.1"},
            timeout_s=self._timeout_s,
            transport=self._transport,
        )
        offer = (res.get("result") or {}).get("offer")
        if not isinstance(offer, dict):
            return None
        return {
            "seller_key": seller_key,
            "variant_id": str(offer.get("variant_id") or variant_id),
            "price_minor": int(offer.get("price_minor") or 0),
            "currency": str(offer.get("currency") or "USD"),
            "in_stock": bool(offer.get("in_stock", True)),
            "source_uri": str(offer.get("url") or ""),
        }

    async def create_checkout_link(self, seller_key: str, variant_id: str, qty: int = 1) -> str:
        clean_id = variant_id.rsplit("/", 1)[-1]
        return f"{self._base_url}/cart/{clean_id}:{max(1, qty)}"
