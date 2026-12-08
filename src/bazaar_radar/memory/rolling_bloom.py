"""Capped 500,000-row LRU 64-bit SimHash slop fingerprint index (~20 MB max)."""

from __future__ import annotations

from datetime import UTC, datetime

from bazaar_radar.ports.storage_port import ICompactMemoryStore


class RollingSlopIndex:
    """Enforces the hard 500k-row LRU cap on persisted 64-bit SimHash slop fingerprints."""

    def __init__(self, store: ICompactMemoryStore, *, max_rows: int = 500_000) -> None:
        self._store = store
        self._max_rows = max_rows

    async def record(
        self,
        *,
        simhash_64: str,
        locale: str,
        domain: str = "",
        seen_at: datetime | None = None,
    ) -> int:
        return await self._store.upsert_slop_fingerprint(
            simhash_64=simhash_64,
            locale=locale,
            domain=domain,
            seen_at=seen_at or datetime.now(UTC),
            max_rows=self._max_rows,
        )

    async def contains(self, simhash_64: str) -> bool:
        return await self._store.has_slop_fingerprint(simhash_64)
