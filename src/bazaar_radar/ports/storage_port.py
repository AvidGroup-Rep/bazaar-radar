"""Bounded compact memory storage port."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class ICompactMemoryStore(Protocol):
    """Port for compact bounded storage (SQLite WAL default, PostgreSQL optional)."""

    async def initialize(self) -> None: ...

    async def close(self) -> None: ...

    async def add_ephemeral_event(
        self,
        *,
        event_type: str,
        locale: str,
        actor_hash: str,
        payload: dict[str, Any],
        observed_at: datetime,
        expires_at: datetime,
    ) -> int: ...

    async def fetch_unconsolidated_events(
        self,
        *,
        now: datetime,
        limit: int = 1000,
    ) -> list[dict[str, Any]]: ...

    async def purge_expired_events(self, *, now: datetime) -> int: ...

    async def get_seller_trust(self, seller_key: str) -> dict[str, Any] | None: ...

    async def upsert_seller_trust(
        self,
        *,
        seller_key: str,
        alpha_verified: float,
        beta_mismatch: float,
        total_checks: int,
        last_consolidated_at: datetime,
    ) -> None: ...

    async def upsert_slop_fingerprint(
        self,
        *,
        simhash_64: str,
        locale: str,
        domain: str,
        seen_at: datetime,
        max_rows: int | None = 500_000,
    ) -> int: ...

    async def has_slop_fingerprint(self, simhash_64: str) -> bool: ...

    async def record_synonym_candidate(
        self,
        *,
        locale: str,
        colloquial_term: str,
        canonical_term: str,
        actor_hash: str,
        observed_at: datetime,
    ) -> int: ...

    async def promote_quorum_synonyms(
        self, *, min_distinct_actors: int = 5
    ) -> list[dict[str, Any]]: ...

    async def get_storage_stats(self) -> dict[str, int]: ...
