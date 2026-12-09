"""Unit, migration, unlimited-growth, and compactness tests for v2 memory primitives."""

from __future__ import annotations

import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import aiosqlite

from bazaar_radar.memory import (
    CategoryPartitionedSlopFilter,
    CompactSlotFilter,
    LogQuantileSketch,
    SleepTimeConsolidator,
    SqliteCompactMemoryStore,
    StorageLimits,
)


def test_log_quantile_sketch_accuracy_merge_and_serialization() -> None:
    s1 = LogQuantileSketch(relative_accuracy=0.01)
    s2 = LogQuantileSketch(relative_accuracy=0.01)
    for i in range(1, 5001):
        s1.add(float(i * 1000))  # 1k .. 5M IRT
    for i in range(5001, 10001):
        s2.add(float(i * 1000))  # 5M .. 10M IRT

    s1.merge(s2)
    assert s1.count == 10_000
    med = s1.median()
    assert med is not None
    # True median of 1_000..10_000_000 is ~5_000_000 -> within 2% relative error
    assert abs(med - 5_000_000.0) / 5_000_000.0 < 0.02

    # 10x currency typo detection
    assert s1.is_scale_outlier(50_000_000.0) is True
    assert s1.is_scale_outlier(500_000.0) is True
    assert s1.is_scale_outlier(4_800_000.0) is False

    blob = s1.to_bytes()
    assert len(blob) < 8_192  # compact binary (< 8 KB even for 4 orders of magnitude)
    restored = LogQuantileSketch.from_bytes(blob)
    assert restored.count == 10_000
    assert restored.median() == med


def test_compact_slot_filter_auto_grow_and_persistence(tmp_path: Path) -> None:
    flt = CompactSlotFilter(initial_capacity=256, auto_grow=True)
    assert flt.memory_bytes == 512  # 256 slots * 2 bytes

    # Insert 600 unique items -> triggers auto-growth beyond initial 256 without error
    for i in range(600):
        assert flt.add(f"doc-{i}") is False

    # Capacity grew automatically to accommodate unlimited growth
    assert flt.capacity >= 512
    assert flt.contains("doc-599") is True
    assert flt.contains("doc-300") is True

    out_file = tmp_path / "slop.brcf"
    written = flt.save(out_file)
    assert written > 0
    reloaded = CompactSlotFilter.load(out_file)
    assert reloaded.contains("doc-599") is True


def test_category_partitioned_slop_filter_unlimited_mode() -> None:
    flt = CategoryPartitionedSlopFilter(max_per_category=None, max_total_fingerprints=None)
    for i in range(500):
        # Distinct 64-bit hashes well separated in Hamming distance
        h = (i * 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF
        flt.check_and_add("smartphones", h)
    assert flt.total_fingerprints == 500
    assert flt.category_count("smartphones") == 500


async def test_sqlite_store_unlimited_mode_and_actor_blob_cleanup(tmp_path: Path) -> None:
    db = tmp_path / "unlimited.db"
    now = datetime(2026, 6, 1, 12, 0, tzinfo=UTC)
    async with SqliteCompactMemoryStore(db, limits=StorageLimits.unlimited()) as store:
        # Insert 1,200 slop rows with unlimited cap -> none evicted
        for i in range(1200):
            total = await store.upsert_slop_fingerprint(
                simhash_64=f"{i:016x}",
                locale="fa",
                domain="example.com",
                seen_at=now + timedelta(seconds=i),
                max_rows=None,
            )
        assert total == 1200

        # Record 5 distinct actors for synonym quorum
        for a in range(5):
            cnt = await store.record_synonym_candidate(
                locale="fa",
                colloquial_term="شارژر گان",
                canonical_term="gan_charger",
                actor_hash=f"actor-{a}",
                observed_at=now,
            )
        assert cnt == 5
        promoted = await store.promote_quorum_synonyms(min_distinct_actors=5)
        assert len(promoted) == 1
        assert promoted[0]["canonical_term"] == "gan_charger"

        # Verify actor_hashes_blob was wiped to 0 bytes after promotion
        conn = store._require_conn()
        cur = await conn.execute(
            "SELECT LENGTH(actor_hashes_blob) FROM learned_synonym_candidates "
            "WHERE colloquial_term = 'شارژر گان'"
        )
        row = await cur.fetchone()
        assert row is not None and int(row[0]) == 0


async def test_sqlite_store_ring_buffer_and_price_sketch_consolidation(tmp_path: Path) -> None:
    db = tmp_path / "ring.db"
    now = datetime(2026, 6, 1, 12, 0, tzinfo=UTC)
    limits = StorageLimits(max_slop_rows=100, max_ephemeral_rows=20, max_synonym_candidates=10)
    async with SqliteCompactMemoryStore(db, limits=limits) as store:
        # Overflow ephemeral ring buffer (35 events with cap=20)
        for i in range(35):
            await store.add_ephemeral_event(
                event_type="price_observed" if i >= 25 else "seller_check",
                locale="fa",
                actor_hash=f"a-{i}",
                payload=(
                    {"category": "charger", "price": 1_500_000 + i * 10_000}
                    if i >= 25
                    else {"seller_key": "seller-hot", "matched": True}
                ),
                observed_at=now + timedelta(seconds=i),
                expires_at=now + timedelta(hours=24),
            )
        stats = await store.get_storage_stats()
        assert stats["ephemeral_events"] <= 20

        # Consolidate batched seller_check + price_observed events
        consolidator = SleepTimeConsolidator(store, slop_max_rows=100)
        report = await consolidator.run_once(now=now + timedelta(minutes=5))
        assert report.price_sketches_updated == 1

        sketch = await store.get_price_sketch("fa", "charger")
        assert sketch is not None
        assert sketch.count == 10
        med = sketch.median()
        assert med is not None and 1_600_000 <= med <= 2_000_000

        # Fast insert timing check for 500 packed WITHOUT ROWID slop rows
        t0 = time.perf_counter()
        for i in range(500):
            await store.upsert_slop_fingerprint(
                simhash_64=f"{i + 10000:016x}",
                locale="fa",
                domain="spam.example",
                seen_at=now + timedelta(seconds=i),
                max_rows=100,
            )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        assert (await store.get_storage_stats())["slop_fingerprints"] == 100
        assert elapsed_ms < 5000.0


async def test_legacy_v03_sqlite_schema_auto_migrates(tmp_path: Path) -> None:
    """Opening a pre-v0.4 TEXT-keyed database migrates transparently without data loss."""
    db = tmp_path / "legacy.db"
    async with aiosqlite.connect(str(db)) as raw:
        await raw.executescript(
            """
            CREATE TABLE slop_fingerprints (
                simhash_64 TEXT PRIMARY KEY,
                locale TEXT NOT NULL,
                seen_domains INTEGER NOT NULL DEFAULT 1,
                last_seen_at TEXT NOT NULL
            );
            INSERT INTO slop_fingerprints
                VALUES ('00000000000000ab', 'fa', 3, '2026-06-01T00:00:00+00:00');
            CREATE TABLE learned_synonym_candidates (
                locale TEXT NOT NULL,
                colloquial_term TEXT NOT NULL,
                canonical_term TEXT NOT NULL,
                distinct_actors INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'pending',
                updated_at TEXT NOT NULL,
                PRIMARY KEY (locale, colloquial_term, canonical_term)
            );
            CREATE TABLE synonym_candidate_actors (
                locale TEXT NOT NULL,
                colloquial_term TEXT NOT NULL,
                canonical_term TEXT NOT NULL,
                actor_hash TEXT NOT NULL,
                PRIMARY KEY (locale, colloquial_term, canonical_term, actor_hash)
            );
            INSERT INTO learned_synonym_candidates
                VALUES ('fa', 'قدیمی', 'legacy_term', 6, 'promoted', '2026-06-01T00:00:00+00:00');
            """
        )
        await raw.commit()

    async with SqliteCompactMemoryStore(db) as store:
        assert await store.has_slop_fingerprint("00000000000000ab") is True
        stats = await store.get_storage_stats()
        assert stats["slop_fingerprints"] == 1
        assert stats["learned_synonym_candidates"] == 1
