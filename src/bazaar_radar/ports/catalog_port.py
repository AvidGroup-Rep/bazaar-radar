"""Marketplace catalog port."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from bazaar_radar.models import NormalizedMoney


@runtime_checkable
class ICatalogProvider(Protocol):
    """Port for external marketplace offer search and checkout link creation."""

    @property
    def marketplace_id(self) -> str: ...

    async def search_offers(
        self,
        normalized_query: str,
        max_price: NormalizedMoney | None,
        limit: int = 10,
    ) -> list[dict[str, Any]]: ...

    async def get_live_offer(self, seller_key: str, variant_id: str) -> dict[str, Any] | None: ...

    async def create_checkout_link(self, seller_key: str, variant_id: str, qty: int = 1) -> str: ...
