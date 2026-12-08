"""Offline Sleep-Time Consolidator with anti-poisoning Quorum >= 5 and 48h TTL purge."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict

from bazaar_radar.memory.bayesian_trust import SellerTrustState, update_seller_trust
from bazaar_radar.memory.rolling_bloom import RollingSlopIndex
from bazaar_radar.ports.storage_port import ICompactMemoryStore


class ConsolidationReport(BaseModel):
    """Summary of one Sleep-Time Consolidation pass."""

    model_config = ConfigDict(strict=True, frozen=True)

    events_processed: int
    sellers_updated: int
    slop_fingerprints_recorded: int
    synonyms_promoted: list[dict[str, Any]]
    expired_events_purged: int


class SleepTimeConsolidator:
    """Consolidates ephemeral events into O(1) Bayesian trust, LRU slop, and quorum synonyms."""

    def __init__(
        self,
        store: ICompactMemoryStore,
        *,
        min_distinct_actors: int = 5,
        slop_max_rows: int = 500_000,
    ) -> None:
        self._store = store
        self._min_distinct_actors = min_distinct_actors
        self._slop_index = RollingSlopIndex(store, max_rows=slop_max_rows)

    async def run_once(
        self,
        *,
        now: datetime | None = None,
        batch_limit: int = 2000,
    ) -> ConsolidationReport:
        check_now = now or datetime.now(UTC)
        events = await self._store.fetch_unconsolidated_events(now=check_now, limit=batch_limit)

        sellers_updated = 0
        slop_recorded = 0

        for ev in events:
            ev_type = str(ev["event_type"])
            payload: dict[str, Any] = ev["payload"]
            ev_time = datetime.fromisoformat(str(ev["observed_at"]))

            if ev_type == "seller_check" and "seller_key" in payload:
                seller_key = str(payload["seller_key"])
                matched = bool(payload.get("matched", False))
                existing_row = await self._store.get_seller_trust(seller_key)
                current = (
                    SellerTrustState(
                        seller_key=existing_row["seller_key"],
                        alpha_verified=existing_row["alpha_verified"],
                        beta_mismatch=existing_row["beta_mismatch"],
                        total_checks=existing_row["total_checks"],
                        last_consolidated_at=datetime.fromisoformat(
                            existing_row["last_consolidated_at"]
                        ),
                    )
                    if existing_row is not None
                    else None
                )
                updated = update_seller_trust(
                    current,
                    seller_key=seller_key,
                    matched=matched,
                    observed_at=ev_time,
                )
                await self._store.upsert_seller_trust(
                    seller_key=updated.seller_key,
                    alpha_verified=updated.alpha_verified,
                    beta_mismatch=updated.beta_mismatch,
                    total_checks=updated.total_checks,
                    last_consolidated_at=updated.last_consolidated_at,
                )
                sellers_updated += 1

            elif ev_type == "slop_seen" and "simhash_64" in payload:
                await self._slop_index.record(
                    simhash_64=str(payload["simhash_64"]),
                    locale=str(ev["locale"]),
                    domain=str(payload.get("domain", "")),
                    seen_at=ev_time,
                )
                slop_recorded += 1

            elif (
                ev_type == "synonym_candidate"
                and "colloquial_term" in payload
                and "canonical_term" in payload
            ):
                await self._store.record_synonym_candidate(
                    locale=str(ev["locale"]),
                    colloquial_term=str(payload["colloquial_term"]),
                    canonical_term=str(payload["canonical_term"]),
                    actor_hash=str(ev["actor_hash"]),
                    observed_at=ev_time,
                )

        promoted = await self._store.promote_quorum_synonyms(
            min_distinct_actors=self._min_distinct_actors
        )
        purged = await self._store.purge_expired_events(now=check_now)

        return ConsolidationReport(
            events_processed=len(events),
            sellers_updated=sellers_updated,
            slop_fingerprints_recorded=slop_recorded,
            synonyms_promoted=promoted,
            expired_events_purged=purged,
        )
