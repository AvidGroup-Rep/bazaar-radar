"""48-hour TTL ephemeral raw event buffer with zero-PII actor hashing."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime, timedelta
from typing import Any

from bazaar_radar.ports.storage_port import ICompactMemoryStore


def hash_actor(session_identifier: str, *, salt: str = "bazaar-radar-v1") -> str:
    """Compute a one-way SHA-256 actor hash (zero raw PII stored)."""
    digest = hashlib.sha256(f"{salt}:{session_identifier}".encode()).hexdigest()
    return digest[:32]


class EphemeralBuffer:
    """Manages short-lived (48h TTL) raw events before Sleep-Time consolidation and purge."""

    def __init__(self, store: ICompactMemoryStore, *, ttl_hours: int = 48) -> None:
        self._store = store
        self._ttl = timedelta(hours=ttl_hours)

    async def record_event(
        self,
        *,
        event_type: str,
        locale: str,
        session_id: str,
        payload: dict[str, Any],
        observed_at: datetime | None = None,
    ) -> int:
        now = observed_at or datetime.now(UTC)
        return await self._store.add_ephemeral_event(
            event_type=event_type,
            locale=locale,
            actor_hash=hash_actor(session_id),
            payload=payload,
            observed_at=now,
            expires_at=now + self._ttl,
        )

    async def purge_expired(self, *, now: datetime | None = None) -> int:
        return await self._store.purge_expired_events(now=now or datetime.now(UTC))
