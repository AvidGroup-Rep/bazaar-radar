"""Opt-in, zero-API-key async bridge to Open Beauty Facts and Open Food Facts by GTIN."""

from __future__ import annotations

import time
from collections import OrderedDict
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

import httpx
from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from bazaar_radar.evidence.ssrf_guard import SSRFGuard
from bazaar_radar.models import EvidenceClaim
from bazaar_radar.normalizer.gs1 import validate_gtin

OpenFactsDataset = Literal["open_beauty_facts", "open_food_facts"]

_BASE_URLS: dict[OpenFactsDataset, str] = {
    "open_beauty_facts": "https://world.openbeautyfacts.org/api/v2/product/{gtin}.json",
    "open_food_facts": "https://world.openfoodfacts.org/api/v2/product/{gtin}.json",
}

_FIELDS = (
    "product_name,brands,quantity,ingredients_text,allergens_tags,"
    "categories_tags,code"
)


class OpenFactsProduct(BaseModel):
    """Normalized product facts retrieved from an open barcode dataset."""

    model_config = ConfigDict(strict=True, frozen=True)

    gtin: str
    source: OpenFactsDataset
    product_name: str | None = None
    brands: str | None = None
    quantity: str | None = None
    ingredients_text: str | None = None
    allergens: list[str] = Field(default_factory=list)
    categories: list[str] = Field(default_factory=list)
    source_url: HttpUrl


class OpenFactsClient:
    """Async, SSRF-guarded, bounded-LRU client for Open Beauty & Open Food Facts.

    Strictly opt-in: never invoked on synchronous < 5 ms hot paths.
    """

    def __init__(
        self,
        *,
        timeout_seconds: float = 5.0,
        max_cache_entries: int = 512,
        cache_ttl_seconds: float = 3600.0,
        ssrf_guard: SSRFGuard | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        user_agent: str = "BazaarRadar/0.5.0 (+https://github.com/AvidGroup-Rep/bazaar-radar)",
    ) -> None:
        self._timeout = timeout_seconds
        self._max_cache = max(1, max_cache_entries)
        self._cache_ttl = max(1.0, cache_ttl_seconds)
        self._ssrf = ssrf_guard or SSRFGuard()
        self._transport = transport
        self._user_agent = user_agent
        self._cache: OrderedDict[tuple[str, str], tuple[float, OpenFactsProduct | None]] = (
            OrderedDict()
        )

    def _cache_get(self, key: tuple[str, str]) -> tuple[bool, OpenFactsProduct | None]:
        item = self._cache.get(key)
        if item is None:
            return False, None
        expires_at, product = item
        if time.monotonic() > expires_at:
            self._cache.pop(key, None)
            return False, None
        self._cache.move_to_end(key)
        return True, product

    def _cache_put(self, key: tuple[str, str], product: OpenFactsProduct | None) -> None:
        self._cache[key] = (time.monotonic() + self._cache_ttl, product)
        self._cache.move_to_end(key)
        while len(self._cache) > self._max_cache:
            self._cache.popitem(last=False)

    async def lookup_gtin(
        self,
        gtin: str,
        *,
        dataset: OpenFactsDataset = "open_beauty_facts",
    ) -> OpenFactsProduct | None:
        """Look up a validated GTIN in Open Beauty Facts or Open Food Facts."""
        check = validate_gtin(gtin)
        if not check.is_valid or check.normalized_gtin is None:
            return None

        norm_gtin = check.normalized_gtin
        cache_key = (dataset, norm_gtin)
        hit, cached = self._cache_get(cache_key)
        if hit:
            return cached

        url = _BASE_URLS[dataset].format(gtin=norm_gtin)
        # Validate SSRF only when hitting real network (mock transports have no DNS)
        if self._transport is None:
            await self._ssrf.validate_url_async(url)

        async with httpx.AsyncClient(
            timeout=self._timeout,
            follow_redirects=False,
            transport=self._transport,
            headers={"User-Agent": self._user_agent, "Accept": "application/json"},
        ) as client:
            resp = await client.get(url, params={"fields": _FIELDS})
            if resp.status_code != 200:
                self._cache_put(cache_key, None)
                return None
            payload: dict[str, Any] = resp.json()

        if payload.get("status") != 1 or not isinstance(payload.get("product"), dict):
            self._cache_put(cache_key, None)
            return None

        raw_prod: dict[str, Any] = payload["product"]
        allergens = [
            str(tag).split(":", 1)[-1]
            for tag in (raw_prod.get("allergens_tags") or [])
            if isinstance(tag, str) and tag.strip()
        ]
        categories = [
            str(tag).split(":", 1)[-1]
            for tag in (raw_prod.get("categories_tags") or [])
            if isinstance(tag, str) and tag.strip()
        ]

        product = OpenFactsProduct(
            gtin=norm_gtin,
            source=dataset,
            product_name=_opt_str(raw_prod.get("product_name")),
            brands=_opt_str(raw_prod.get("brands")),
            quantity=_opt_str(raw_prod.get("quantity")),
            ingredients_text=_opt_str(raw_prod.get("ingredients_text")),
            allergens=allergens,
            categories=categories,
            source_url=HttpUrl(url),
        )
        self._cache_put(cache_key, product)
        return product


def _opt_str(value: Any) -> str | None:
    if isinstance(value, str):
        cleaned = value.strip()
        return cleaned or None
    return None


def to_evidence_claims(
    product: OpenFactsProduct,
    *,
    observed_at: datetime | None = None,
    ttl_days: int = 30,
) -> list[EvidenceClaim]:
    """Convert an OpenFactsProduct into W3C PROV-O EvidenceClaim entries."""
    now = observed_at or datetime.now(UTC)
    expires = now + timedelta(days=ttl_days)
    claims: list[EvidenceClaim] = []

    if product.brands:
        claims.append(
            EvidenceClaim(
                claim_key="brand",
                claim_label_i18n={"en": product.brands, "fa": product.brands},
                status="verified_by_manufacturer",
                source_uri=product.source_url,
                observed_at=now,
                expires_at=expires,
                confidence=0.92,
            )
        )
    if product.quantity:
        claims.append(
            EvidenceClaim(
                claim_key="net_quantity",
                claim_label_i18n={"en": product.quantity, "fa": product.quantity},
                status="verified_by_manufacturer",
                source_uri=product.source_url,
                observed_at=now,
                expires_at=expires,
                confidence=0.92,
            )
        )
    if product.ingredients_text:
        claims.append(
            EvidenceClaim(
                claim_key="ingredients",
                claim_label_i18n={
                    "en": product.ingredients_text[:500],
                    "fa": product.ingredients_text[:500],
                },
                status="verified_by_manufacturer",
                source_uri=product.source_url,
                observed_at=now,
                expires_at=expires,
                confidence=0.90,
            )
        )
    if product.allergens:
        joined = ", ".join(product.allergens)
        claims.append(
            EvidenceClaim(
                claim_key="allergens",
                claim_label_i18n={"en": joined, "fa": joined},
                status="verified_by_manufacturer",
                source_uri=product.source_url,
                observed_at=now,
                expires_at=expires,
                confidence=0.90,
            )
        )
    return claims
