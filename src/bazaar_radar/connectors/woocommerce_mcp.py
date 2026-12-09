"""Official WordPress WooCommerce `mcp-adapter` connector (/wp-json/mcp)."""

from __future__ import annotations

import base64
from typing import Any
from urllib.parse import urlencode

import httpx

from bazaar_radar.connectors.http_json import request_json_safe, sanitize_untrusted_text
from bazaar_radar.evidence.ssrf_guard import SSRFGuard
from bazaar_radar.models import NormalizedMoney


class WooCommerceMcpCatalogAdapter:
    """Implements `ICatalogProvider` over WordPress's official `mcp-adapter` plugin."""

    def __init__(
        self,
        base_url: str,
        username: str | None = None,
        app_password: str | None = None,
        *,
        endpoint_path: str = "/wp-json/mcp",
        bearer_token: str | None = None,
        marketplace_id: str = "woocommerce",
        timeout_s: float = 8.0,
        ssrf: SSRFGuard | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._endpoint_path = "/" + endpoint_path.lstrip("/")
        self._marketplace_id = marketplace_id
        self._timeout_s = timeout_s
        self._ssrf = ssrf or SSRFGuard()
        self._transport = transport
        self._headers: dict[str, str] = {}
        if bearer_token:
            self._headers["X-Bazaar-Radar-Token"] = bearer_token
        elif username and app_password:
            token = base64.b64encode(f"{username}:{app_password}".encode()).decode("ascii")
            self._headers["Authorization"] = f"Basic {token}"

    @property
    def marketplace_id(self) -> str:
        return self._marketplace_id

    async def search_offers(
        self,
        normalized_query: str,
        max_price: NormalizedMoney | None,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        rpc = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": "woocommerce/list-products",
                "arguments": {"search": normalized_query, "per_page": limit},
            },
        }
        res = await request_json_safe(
            f"{self._base_url}{self._endpoint_path}",
            ssrf=self._ssrf,
            payload=rpc,
            headers=self._headers,
            timeout_s=self._timeout_s,
            transport=self._transport,
        )
        raw_items = (res.get("result") or {}).get("products") or []
        offers: list[dict[str, Any]] = []
        for it in raw_items:
            if not isinstance(it, dict):
                continue
            price = int(it.get("price") or 0)
            if max_price is not None and price > max_price.amount_minor:
                continue
            offers.append(
                {
                    "seller_key": f"woo:{self._marketplace_id}",
                    "variant_id": str(it.get("id") or ""),
                    "title": sanitize_untrusted_text(str(it.get("name") or ""), 200),
                    "price_minor": price,
                    "currency": str(it.get("currency") or "IRT"),
                    "in_stock": bool(it.get("in_stock", True)),
                    "source_uri": str(it.get("permalink") or ""),
                }
            )
        return offers[:limit]

    async def get_live_offer(self, seller_key: str, variant_id: str) -> dict[str, Any] | None:
        rpc = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": "woocommerce/get-product", "arguments": {"id": variant_id}},
        }
        res = await request_json_safe(
            f"{self._base_url}{self._endpoint_path}",
            ssrf=self._ssrf,
            payload=rpc,
            headers=self._headers,
            timeout_s=self._timeout_s,
            transport=self._transport,
        )
        prod = (res.get("result") or {}).get("product")
        if not isinstance(prod, dict):
            return None
        return {
            "seller_key": seller_key,
            "variant_id": str(prod.get("id") or variant_id),
            "price_minor": int(prod.get("price") or 0),
            "currency": str(prod.get("currency") or "IRT"),
            "in_stock": bool(prod.get("in_stock", True)),
            "source_uri": str(prod.get("permalink") or ""),
        }

    async def create_checkout_link(self, seller_key: str, variant_id: str, qty: int = 1) -> str:
        qs = urlencode({"add-to-cart": variant_id, "quantity": max(1, qty)})
        return f"{self._base_url}/checkout/?{qs}"
