"""Geographic delivery SLA port."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class IGeoSlaProvider(Protocol):
    """Port for estimating shipping and delivery SLAs between locations."""

    async def estimate_delivery_sla(
        self,
        origin_city: str,
        dest_city: str,
        dest_district: str | None = None,
    ) -> dict[str, Any]: ...
