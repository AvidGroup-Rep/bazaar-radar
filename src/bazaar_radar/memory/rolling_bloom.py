"""Capped 64-bit SimHash slop indexes: persistent 500k store & O(1) category-partitioned ring."""

from __future__ import annotations

from collections import OrderedDict
from datetime import UTC, datetime

from bazaar_radar.ports.storage_port import ICompactMemoryStore


def _simhash_5_slices(simhash: int) -> tuple[int, int, int, int, int]:
    """Split 64-bit SimHash into 5 disjoint slices (4x13-bit + 1x12-bit).

    By the Pigeonhole Principle, any two 64-bit hashes with Hamming distance <= 4
    MUST share at least one identical slice among the 5 slices (100% recall in O(1)).
    """
    return (
        (0 << 16) | (simhash & 0x1FFF),
        (1 << 16) | ((simhash >> 13) & 0x1FFF),
        (2 << 16) | ((simhash >> 26) & 0x1FFF),
        (3 << 16) | ((simhash >> 39) & 0x1FFF),
        (4 << 16) | ((simhash >> 52) & 0x0FFF),
    )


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


class CategoryPartitionedSlopFilter:
    """Category-partitioned O(1) 64-bit SimHash near-duplicate ring for 10M+ review streams.

    Isolates LRU budgets per `category_id` so high-volume categories (e.g. smartphones)
    never evict review fingerprints of lower-volume categories, while strictly capping
    per-worker RAM under ~10 MB by default (`max_total_fingerprints=100_000`) for safe
    co-located single-server multi-worker deployments.
    """

    def __init__(
        self,
        *,
        max_per_category: int = 10_000,
        max_total_fingerprints: int = 100_000,
        hamming_threshold: int = 4,
    ) -> None:
        if not (0 <= hamming_threshold <= 4):
            raise ValueError("hamming_threshold must be between 0 and 4 for 5-slice pigeonhole.")
        self._max_per_cat = max(16, max_per_category)
        self._max_total = max(self._max_per_cat, max_total_fingerprints)
        self._hamming = hamming_threshold
        self._total_count = 0
        self._cat_lru: dict[str, OrderedDict[int, None]] = {}
        self._cat_buckets: dict[str, dict[int, set[int]]] = {}
        self._cat_touch_order: OrderedDict[str, None] = OrderedDict()

    @property
    def total_fingerprints(self) -> int:
        return self._total_count

    def category_count(self, category_id: str) -> int:
        key = category_id.strip().lower() or "general"
        lru = self._cat_lru.get(key)
        return len(lru) if lru is not None else 0

    def _evict_oldest_in_category(self, cat_key: str) -> None:
        lru = self._cat_lru.get(cat_key)
        if not lru:
            return
        old_hash, _ = lru.popitem(last=False)
        self._total_count -= 1
        buckets = self._cat_buckets[cat_key]
        for sl in _simhash_5_slices(old_hash):
            bucket = buckets.get(sl)
            if bucket is not None:
                bucket.discard(old_hash)
                if not bucket:
                    del buckets[sl]
        if not lru:
            self._cat_lru.pop(cat_key, None)
            self._cat_buckets.pop(cat_key, None)
            self._cat_touch_order.pop(cat_key, None)

    def has_near_duplicate(self, category_id: str, simhash_int: int) -> bool:
        """Return True in O(1) expected time if a SimHash within Hamming <= 4 exists in category."""
        cat_key = category_id.strip().lower() or "general"
        lru = self._cat_lru.get(cat_key)
        if not lru:
            return False
        if simhash_int in lru:
            lru.move_to_end(simhash_int)
            return True
        buckets = self._cat_buckets[cat_key]
        for sl in _simhash_5_slices(simhash_int):
            candidates = buckets.get(sl)
            if candidates:
                for cand in candidates:
                    if (simhash_int ^ cand).bit_count() <= self._hamming:
                        lru.move_to_end(cand)
                        return True
        return False

    def check_and_add(self, category_id: str, simhash_int: int) -> bool:
        """Return True if near-duplicate exists in category; else insert and return False."""
        cat_key = category_id.strip().lower() or "general"
        if self.has_near_duplicate(cat_key, simhash_int):
            self._cat_touch_order[cat_key] = None
            self._cat_touch_order.move_to_end(cat_key)
            return True

        lru = self._cat_lru.get(cat_key)
        if lru is None:
            lru = OrderedDict()
            self._cat_lru[cat_key] = lru
            self._cat_buckets[cat_key] = {}

        while len(lru) >= self._max_per_cat:
            self._evict_oldest_in_category(cat_key)
        while self._total_count >= self._max_total and self._cat_touch_order:
            oldest_cat = next(iter(self._cat_touch_order))
            self._evict_oldest_in_category(oldest_cat)

        lru[simhash_int] = None
        self._total_count += 1
        buckets = self._cat_buckets[cat_key]
        for sl in _simhash_5_slices(simhash_int):
            bset = buckets.get(sl)
            if bset is None:
                buckets[sl] = {simhash_int}
            else:
                bset.add(simhash_int)
        self._cat_touch_order[cat_key] = None
        self._cat_touch_order.move_to_end(cat_key)
        return False
