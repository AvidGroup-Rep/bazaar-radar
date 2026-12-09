"""Compact SimHash slop indexes: persistent store, O(1) category ring, and 2-byte slot filter."""

from __future__ import annotations

import hashlib
import struct
from collections import OrderedDict
from datetime import UTC, datetime
from pathlib import Path
from typing import Self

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
    """Persistent 64-bit SimHash slop index with optional LRU cap (`max_rows=None` = unlimited)."""

    def __init__(self, store: ICompactMemoryStore, *, max_rows: int | None = 500_000) -> None:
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


class CompactSlotFilter:
    """2-byte-per-slot rotating Cuckoo-style fingerprint filter (~2 MB per 1M fingerprints).

    Uses a flat `bytearray` (zero per-item Python object overhead) with 4x 16-bit slots
    per bucket and two-choice bucket hashing. Supports:
    - O(1) lookup & insertion (~microseconds, zero SQLite lock)
    - Rotating two-generation aging (`rotate_on_load`) or dynamic 2x auto-growth (`auto_grow=True`)
      so high-scale deployments never hit a hard ceiling unless explicitly bounded
    - Direct binary save/load for instant startup across worker restarts
    """

    __slots__ = (
        "_auto_grow",
        "_bucket_mask",
        "_count",
        "_data",
        "_max_buckets",
        "_num_buckets",
        "_prev_data",
        "_slots_per_bucket",
    )

    _MAGIC = b"BRCF01"
    _HDR = struct.Struct("<6sIIQ?")

    def __init__(
        self,
        *,
        initial_capacity: int = 131_072,
        slots_per_bucket: int = 4,
        auto_grow: bool = True,
        max_capacity: int | None = None,
    ) -> None:
        if slots_per_bucket < 2 or slots_per_bucket > 8:
            raise ValueError("slots_per_bucket must be between 2 and 8.")
        min_buckets = max(64, (initial_capacity + slots_per_bucket - 1) // slots_per_bucket)
        # Round up to power of two for fast bitmask indexing
        num_buckets = 1 << (min_buckets - 1).bit_length()
        self._slots_per_bucket = slots_per_bucket
        self._num_buckets = num_buckets
        self._bucket_mask = num_buckets - 1
        self._data = bytearray(num_buckets * slots_per_bucket * 2)
        self._prev_data: bytearray | None = None
        self._count = 0
        self._auto_grow = auto_grow
        if max_capacity is not None:
            max_b = max(num_buckets, (max_capacity + slots_per_bucket - 1) // slots_per_bucket)
            self._max_buckets: int | None = 1 << (max_b - 1).bit_length()
        else:
            self._max_buckets = None

    @property
    def count(self) -> int:
        return self._count

    @property
    def capacity(self) -> int:
        return self._num_buckets * self._slots_per_bucket

    @property
    def memory_bytes(self) -> int:
        return len(self._data) + (len(self._prev_data) if self._prev_data is not None else 0)

    def _hash_item(self, item: str | int) -> tuple[int, int, int]:
        raw = (
            item.encode("utf-8")
            if isinstance(item, str)
            else item.to_bytes(8, "little", signed=True)
        )
        digest = hashlib.blake2b(raw, digest_size=12).digest()
        b1, b2_mix, fp_raw = struct.unpack("<IIH", digest[:10])
        fp = (fp_raw & 0xFFFF) or 1  # 0 denotes empty slot
        i1 = b1 & self._bucket_mask
        # Cuckoo alternate bucket derived from fingerprint
        fp_mix = ((fp * 0x5BD1E995) ^ (fp >> 7)) & 0xFFFFFFFF
        i2 = (i1 ^ fp_mix ^ (b2_mix & 0xFF)) & self._bucket_mask
        return i1, i2, fp

    def _bucket_contains(self, buf: bytearray, bucket_idx: int, fp: int) -> bool:
        base = bucket_idx * self._slots_per_bucket * 2
        hi = fp >> 8
        lo = fp & 0xFF
        end = base + self._slots_per_bucket * 2
        return any(buf[pos] == lo and buf[pos + 1] == hi for pos in range(base, end, 2))

    def _bucket_insert(self, buf: bytearray, bucket_idx: int, fp: int) -> bool:
        base = bucket_idx * self._slots_per_bucket * 2
        hi = fp >> 8
        lo = fp & 0xFF
        end = base + self._slots_per_bucket * 2
        for pos in range(base, end, 2):
            if buf[pos] == 0 and buf[pos + 1] == 0:
                buf[pos] = lo
                buf[pos + 1] = hi
                return True
        return False

    def contains(self, item: str | int) -> bool:
        """O(1) membership test across primary, alternate, and previous generation tables."""
        i1, i2, fp = self._hash_item(item)
        if self._bucket_contains(self._data, i1, fp) or self._bucket_contains(self._data, i2, fp):
            return True
        if self._prev_data is not None:
            prev_mask = (len(self._prev_data) // (self._slots_per_bucket * 2)) - 1
            if self._bucket_contains(self._prev_data, i1 & prev_mask, fp):
                return True
            if self._bucket_contains(self._prev_data, i2 & prev_mask, fp):
                return True
        return False

    def _rotate_or_grow(self) -> None:
        can_grow = self._auto_grow and (
            self._max_buckets is None or self._num_buckets * 2 <= self._max_buckets
        )
        if can_grow:
            # Double table capacity while retaining previous generation for zero-miss transition
            self._prev_data = self._data
            self._num_buckets *= 2
            self._bucket_mask = self._num_buckets - 1
            self._data = bytearray(self._num_buckets * self._slots_per_bucket * 2)
            self._count = 0
        else:
            # Fixed-budget rotating generation: preserve hot previous window, fresh active table
            self._prev_data = self._data
            self._data = bytearray(self._num_buckets * self._slots_per_bucket * 2)
            self._count = 0

    def add(self, item: str | int) -> bool:
        """Insert item; returns True if already seen, False if newly added."""
        if self.contains(item):
            return True
        if self._count >= int(self.capacity * 0.85):
            self._rotate_or_grow()
        i1, i2, fp = self._hash_item(item)
        if self._bucket_insert(self._data, i1, fp) or self._bucket_insert(self._data, i2, fp):
            self._count += 1
            return False
        # Both buckets full -> overwrite deterministic slot in active table (or rotate)
        self._rotate_or_grow()
        i1, i2, fp = self._hash_item(item)
        self._bucket_insert(self._data, i1, fp)
        self._count += 1
        return False

    def save(self, path: Path | str) -> int:
        """Persist raw binary filter to disk; returns total bytes written."""
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        header = self._HDR.pack(
            self._MAGIC,
            self._num_buckets,
            self._slots_per_bucket,
            self._count,
            self._auto_grow,
        )
        payload = header + bytes(self._data)
        target.write_bytes(payload)
        return len(payload)

    @classmethod
    def load(cls, path: Path | str, *, max_capacity: int | None = None) -> Self:
        """Restore a persisted binary filter in a single read."""
        raw = Path(path).read_bytes()
        hdr_sz = cls._HDR.size
        if len(raw) < hdr_sz:
            raise ValueError("Truncated CompactSlotFilter file.")
        magic, num_buckets, slots_per_bucket, count, auto_grow = cls._HDR.unpack_from(raw, 0)
        if magic != cls._MAGIC:
            raise ValueError("Invalid CompactSlotFilter magic header.")
        expected = num_buckets * slots_per_bucket * 2
        if len(raw) < hdr_sz + expected:
            raise ValueError("Corrupted CompactSlotFilter payload length.")
        obj = cls(
            initial_capacity=num_buckets * slots_per_bucket,
            slots_per_bucket=slots_per_bucket,
            auto_grow=auto_grow,
            max_capacity=max_capacity,
        )
        obj._data = bytearray(raw[hdr_sz : hdr_sz + expected])
        obj._count = count
        return obj


class CategoryPartitionedSlopFilter:
    """Category-partitioned O(1) 64-bit SimHash near-duplicate ring for 10M+ review streams.

    Isolates LRU budgets per `category_id` so high-volume categories (e.g. smartphones)
    never evict review fingerprints of lower-volume categories. Defaults cap per-worker
    RAM under ~10 MB (`max_total_fingerprints=100_000`), while passing `None` removes
    caps so deployments with ample RAM can grow without artificial limits.
    """

    def __init__(
        self,
        *,
        max_per_category: int | None = 10_000,
        max_total_fingerprints: int | None = 100_000,
        hamming_threshold: int = 4,
    ) -> None:
        if not (0 <= hamming_threshold <= 4):
            raise ValueError("hamming_threshold must be between 0 and 4 for 5-slice pigeonhole.")
        self._max_per_cat = max(16, max_per_category) if max_per_category is not None else None
        if max_total_fingerprints is not None:
            floor = self._max_per_cat or 16
            self._max_total: int | None = max(floor, max_total_fingerprints)
        else:
            self._max_total = None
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

        if self._max_per_cat is not None:
            while len(lru) >= self._max_per_cat:
                self._evict_oldest_in_category(cat_key)
        if self._max_total is not None:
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
