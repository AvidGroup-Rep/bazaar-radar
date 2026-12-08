"""External market research source provider port."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class ISourceProvider(Protocol):
    """Port for 30-day market research data sources (RSS, web, forums, etc.)."""

    @property
    def provider_id(self) -> str: ...

    @property
    def supported_locales(self) -> frozenset[str]: ...

    async def fetch_recent(
        self,
        query: str,
        locale: str,
        window_days: int = 30,
        limit: int = 15,
    ) -> list[dict[str, Any]]: ...
