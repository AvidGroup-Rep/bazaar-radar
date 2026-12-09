"""SQLite 3 WAL compact memory store with WITHOUT ROWID packing and configurable growth."""

from __future__ import annotations

import hashlib
import json
import struct
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from types import TracebackType
from typing import Any, Self

import aiosqlite

from bazaar_radar.memory.price_sketch import LogQuantileSketch

_U32_STRUCT = struct.Struct("<I")
_MAX_PENDING_ACTOR_SLOTS = 16  # 64 bytes max per pending synonym candidate; wiped to 0B on promote

_SCHEMA_SQL = """
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;
PRAGMA auto_vacuum = INCREMENTAL;
PRAGMA temp_store = MEMORY;

CREATE TABLE IF NOT EXISTS ephemeral_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type TEXT NOT NULL,
    locale TEXT NOT NULL,
    actor_hash TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    observed_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    consolidated INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_ephemeral_expires ON ephemeral_events (expires_at);
CREATE INDEX IF NOT EXISTS idx_ephemeral_unconsolidated ON ephemeral_events (consolidated, id);

CREATE TABLE IF NOT EXISTS seller_trust_compact (
    seller_key TEXT PRIMARY KEY,
    alpha_verified REAL NOT NULL,
    beta_mismatch REAL NOT NULL,
    total_checks INTEGER NOT NULL,
    last_consolidated_at TEXT NOT NULL
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS slop_fingerprints (
    simhash_i64 INTEGER PRIMARY KEY,
    locale TEXT NOT NULL,
    seen_domains INTEGER NOT NULL DEFAULT 1,
    last_seen_epoch INTEGER NOT NULL
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS idx_slop_last_seen_epoch ON slop_fingerprints (last_seen_epoch);

CREATE TABLE IF NOT EXISTS learned_synonym_candidates (
    locale TEXT NOT NULL,
    colloquial_term TEXT NOT NULL,
    canonical_term TEXT NOT NULL,
    distinct_actors INTEGER NOT NULL DEFAULT 0,
    actor_hashes_blob BLOB NOT NULL DEFAULT X'',
    status TEXT NOT NULL DEFAULT 'pending',
    updated_epoch INTEGER NOT NULL,
    PRIMARY KEY (locale, colloquial_term, canonical_term)
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS idx_synonym_pending_lru
    ON learned_synonym_candidates (status, updated_epoch);

CREATE TABLE IF NOT EXISTS category_price_sketches (
    locale TEXT NOT NULL,
    category TEXT NOT NULL,
    sketch_blob BLOB NOT NULL,
    updated_epoch INTEGER NOT NULL,
    PRIMARY KEY (locale, category)
) WITHOUT ROWID;
"""


@dataclass(frozen=True)
class StorageLimits:
    """Configurable retention bounds (`None` disables a cap for unlimited growth)."""

    max_slop_rows: int | None = 500_000
    max_ephemeral_rows: int | None = 50_000
    max_synonym_candidates: int | None = 25_000
    evict_batch_size: int = 1_000

    @classmethod
    def unlimited(cls) -> StorageLimits:
        """Disable all row ceilings so self-learning storage can grow unboundedly."""
        return cls(
            max_slop_rows=None,
            max_ephemeral_rows=None,
            max_synonym_candidates=None,
            evict_batch_size=1_000,
        )


def _simhash_to_i64(simhash_64: str) -> int:
    """Pack a 64-bit hex SimHash (or arbitrary key) into a signed SQLite 8-byte INTEGER."""
    cleaned = simhash_64.strip().lower().removeprefix("0x")
    try:
        u64 = int(cleaned, 16) & 0xFFFFFFFFFFFFFFFF
    except ValueError:
        digest = hashlib.blake2b(cleaned.encode("utf-8"), digest_size=8).digest()
        u64 = int.from_bytes(digest, "big", signed=False)
    return u64 - (1 << 64) if u64 >= (1 << 63) else u64


def _dt_to_epoch(dt: datetime) -> int:
    if dt.tzinfo is None:
        return int(dt.replace(tzinfo=UTC).timestamp())
    return int(dt.timestamp())


def _actor_u32(actor_hash: str) -> int:
    digest = hashlib.blake2b(actor_hash.encode("utf-8"), digest_size=4).digest()
    val: int = _U32_STRUCT.unpack(digest)[0]
    return val


def _merge_actor_blob(existing: bytes, actor_u32: int) -> tuple[bytes, int]:
    """Append a 4-byte actor fingerprint if unseen (capped at 64B, exact quorum up to 16)."""
    seen: set[int] = set()
    for pos in range(0, len(existing) - (len(existing) % 4), 4):
        seen.add(_U32_STRUCT.unpack_from(existing, pos)[0])
    if actor_u32 in seen:
        return existing, len(seen)
    if len(seen) >= _MAX_PENDING_ACTOR_SLOTS:
        return existing, len(seen)
    seen.add(actor_u32)
    return existing + _U32_STRUCT.pack(actor_u32), len(seen)


class SqliteCompactMemoryStore:
    """Async SQLite WAL store with WITHOUT ROWID packing, O(1) batch LRU, and scalable caps."""

    def __init__(
        self,
        db_path: Path | str,
        *,
        limits: StorageLimits | None = None,
    ) -> None:
        self._db_path = Path(db_path)
        self._limits = limits or StorageLimits()
        self._conn: aiosqlite.Connection | None = None
        self._slop_count = 0
        self._ephemeral_count = 0
        self._synonym_count = 0

    @property
    def db_path(self) -> Path:
        return self._db_path

    @property
    def limits(self) -> StorageLimits:
        return self._limits

    async def initialize(self) -> None:
        if self._db_path != Path(":memory:"):
            self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = await aiosqlite.connect(str(self._db_path))
        self._conn.row_factory = aiosqlite.Row
        await self._migrate_legacy_tables_if_needed(self._conn)
        await self._conn.executescript(_SCHEMA_SQL)
        await self._conn.commit()
        self._slop_count = await self._count_table("slop_fingerprints")
        self._ephemeral_count = await self._count_table("ephemeral_events")
        self._synonym_count = await self._count_table("learned_synonym_candidates")

    async def _migrate_legacy_tables_if_needed(self, conn: aiosqlite.Connection) -> None:
        """Upgrade pre-v0.4 TEXT-keyed slop/synonym tables cleanly if opening an existing DB."""
        cur = await conn.execute("PRAGMA table_info(slop_fingerprints)")
        slop_cols = {str(r["name"]) for r in await cur.fetchall()}
        if slop_cols and "simhash_64" in slop_cols and "simhash_i64" not in slop_cols:
            old_rows = await (
                await conn.execute(
                    "SELECT simhash_64, locale, seen_domains, last_seen_at FROM slop_fingerprints"
                )
            ).fetchall()
            await conn.execute("DROP TABLE slop_fingerprints")
            await conn.execute(
                """
                CREATE TABLE slop_fingerprints (
                    simhash_i64 INTEGER PRIMARY KEY,
                    locale TEXT NOT NULL,
                    seen_domains INTEGER NOT NULL DEFAULT 1,
                    last_seen_epoch INTEGER NOT NULL
                ) WITHOUT ROWID
                """
            )
            if old_rows:
                migrated = [
                    (
                        _simhash_to_i64(str(r["simhash_64"])),
                        str(r["locale"]),
                        int(r["seen_domains"]),
                        _dt_to_epoch(datetime.fromisoformat(str(r["last_seen_at"]))),
                    )
                    for r in old_rows
                ]
                await conn.executemany(
                    """
                    INSERT OR REPLACE INTO slop_fingerprints (
                        simhash_i64, locale, seen_domains, last_seen_epoch
                    ) VALUES (?, ?, ?, ?)
                    """,
                    migrated,
                )

        cur_syn = await conn.execute("PRAGMA table_info(learned_synonym_candidates)")
        syn_cols = {str(r["name"]) for r in await cur_syn.fetchall()}
        if syn_cols and "actor_hashes_blob" not in syn_cols:
            old_syn = await (
                await conn.execute(
                    """
                    SELECT locale, colloquial_term, canonical_term,
                           distinct_actors, status, updated_at
                    FROM learned_synonym_candidates
                    """
                )
            ).fetchall()
            await conn.execute("DROP TABLE IF EXISTS synonym_candidate_actors")
            await conn.execute("DROP TABLE learned_synonym_candidates")
            await conn.execute(
                """
                CREATE TABLE learned_synonym_candidates (
                    locale TEXT NOT NULL,
                    colloquial_term TEXT NOT NULL,
                    canonical_term TEXT NOT NULL,
                    distinct_actors INTEGER NOT NULL DEFAULT 0,
                    actor_hashes_blob BLOB NOT NULL DEFAULT X'',
                    status TEXT NOT NULL DEFAULT 'pending',
                    updated_epoch INTEGER NOT NULL,
                    PRIMARY KEY (locale, colloquial_term, canonical_term)
                ) WITHOUT ROWID
                """
            )
            if old_syn:
                await conn.executemany(
                    """
                    INSERT OR REPLACE INTO learned_synonym_candidates (
                        locale, colloquial_term, canonical_term,
                        distinct_actors, actor_hashes_blob, status, updated_epoch
                    ) VALUES (?, ?, ?, ?, X'', ?, ?)
                    """,
                    [
                        (
                            str(r["locale"]),
                            str(r["colloquial_term"]),
                            str(r["canonical_term"]),
                            int(r["distinct_actors"]),
                            str(r["status"]),
                            _dt_to_epoch(datetime.fromisoformat(str(r["updated_at"]))),
                        )
                        for r in old_syn
                    ],
                )
            await conn.commit()

    async def _count_table(self, table_name: str) -> int:
        queries = {
            "slop_fingerprints": "SELECT COUNT(*) FROM slop_fingerprints",
            "ephemeral_events": "SELECT COUNT(*) FROM ephemeral_events",
            "learned_synonym_candidates": "SELECT COUNT(*) FROM learned_synonym_candidates",
        }
        conn = self._require_conn()
        cur = await conn.execute(queries[table_name])
        row = await cur.fetchone()
        return int(row[0]) if row is not None else 0

    async def close(self) -> None:
        if self._conn is not None:
            await self._conn.close()
            self._conn = None

    async def __aenter__(self) -> Self:
        await self.initialize()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        _ = (exc_type, exc_val, exc_tb)
        await self.close()

    def _require_conn(self) -> aiosqlite.Connection:
        if self._conn is None:
            raise RuntimeError("SqliteCompactMemoryStore must be initialized before use.")
        return self._conn

    async def add_ephemeral_event(
        self,
        *,
        event_type: str,
        locale: str,
        actor_hash: str,
        payload: dict[str, Any],
        observed_at: datetime,
        expires_at: datetime,
    ) -> int:
        conn = self._require_conn()
        cursor = await conn.execute(
            """
            INSERT INTO ephemeral_events (
                event_type, locale, actor_hash, payload_json, observed_at, expires_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                event_type,
                locale,
                actor_hash,
                json.dumps(payload, separators=(",", ":"), ensure_ascii=False),
                observed_at.isoformat(),
                expires_at.isoformat(),
            ),
        )
        self._ephemeral_count += 1
        max_ephem = self._limits.max_ephemeral_rows
        if max_ephem is not None:
            slack = 0 if max_ephem <= 500 else min(self._limits.evict_batch_size, max_ephem // 20)
            if self._ephemeral_count > max_ephem + slack:
                excess = self._ephemeral_count - max_ephem
                del_cur = await conn.execute(
                    """
                    DELETE FROM ephemeral_events
                    WHERE id IN (
                        SELECT id FROM ephemeral_events
                        ORDER BY consolidated DESC, id ASC
                        LIMIT ?
                    )
                    """,
                    (excess,),
                )
                self._ephemeral_count = max(0, self._ephemeral_count - max(0, del_cur.rowcount))
        await conn.commit()
        return int(cursor.lastrowid or 0)

    async def fetch_unconsolidated_events(
        self,
        *,
        now: datetime,
        limit: int = 1000,
    ) -> list[dict[str, Any]]:
        conn = self._require_conn()
        cursor = await conn.execute(
            """
            SELECT id, event_type, locale, actor_hash, payload_json, observed_at, expires_at
            FROM ephemeral_events
            WHERE consolidated = 0 AND expires_at >= ?
            ORDER BY id ASC
            LIMIT ?
            """,
            (now.isoformat(), limit),
        )
        rows = await cursor.fetchall()
        events: list[dict[str, Any]] = []
        ids: list[int] = []
        for row in rows:
            eid = int(row["id"])
            ids.append(eid)
            events.append(
                {
                    "id": eid,
                    "event_type": str(row["event_type"]),
                    "locale": str(row["locale"]),
                    "actor_hash": str(row["actor_hash"]),
                    "payload": json.loads(str(row["payload_json"])),
                    "observed_at": str(row["observed_at"]),
                    "expires_at": str(row["expires_at"]),
                }
            )
        if ids:
            await conn.executemany(
                "UPDATE ephemeral_events SET consolidated = 1 WHERE id = ?",
                [(eid,) for eid in ids],
            )
            await conn.commit()
        return events

    async def purge_expired_events(self, *, now: datetime) -> int:
        conn = self._require_conn()
        cursor = await conn.execute(
            "DELETE FROM ephemeral_events WHERE expires_at < ?",
            (now.isoformat(),),
        )
        purged = max(0, int(cursor.rowcount))
        self._ephemeral_count = max(0, self._ephemeral_count - purged)
        await conn.commit()
        await conn.execute("PRAGMA incremental_vacuum;")
        if self._db_path != Path(":memory:"):
            await conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
        return purged

    async def get_seller_trust(self, seller_key: str) -> dict[str, Any] | None:
        conn = self._require_conn()
        cursor = await conn.execute(
            """
            SELECT seller_key, alpha_verified, beta_mismatch, total_checks, last_consolidated_at
            FROM seller_trust_compact
            WHERE seller_key = ?
            """,
            (seller_key,),
        )
        row = await cursor.fetchone()
        if row is None:
            return None
        return {
            "seller_key": str(row["seller_key"]),
            "alpha_verified": float(row["alpha_verified"]),
            "beta_mismatch": float(row["beta_mismatch"]),
            "total_checks": int(row["total_checks"]),
            "last_consolidated_at": str(row["last_consolidated_at"]),
        }

    async def upsert_seller_trust(
        self,
        *,
        seller_key: str,
        alpha_verified: float,
        beta_mismatch: float,
        total_checks: int,
        last_consolidated_at: datetime,
    ) -> None:
        conn = self._require_conn()
        await conn.execute(
            """
            INSERT INTO seller_trust_compact (
                seller_key, alpha_verified, beta_mismatch, total_checks, last_consolidated_at
            ) VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(seller_key) DO UPDATE SET
                alpha_verified = excluded.alpha_verified,
                beta_mismatch = excluded.beta_mismatch,
                total_checks = excluded.total_checks,
                last_consolidated_at = excluded.last_consolidated_at
            """,
            (
                seller_key,
                alpha_verified,
                beta_mismatch,
                total_checks,
                last_consolidated_at.isoformat(),
            ),
        )
        await conn.commit()

    async def upsert_seller_trust_batch(
        self,
        records: list[tuple[str, float, float, int, datetime]],
    ) -> None:
        """Persist a batch of seller trust updates inside a single SQLite transaction."""
        if not records:
            return
        conn = self._require_conn()
        await conn.executemany(
            """
            INSERT INTO seller_trust_compact (
                seller_key, alpha_verified, beta_mismatch, total_checks, last_consolidated_at
            ) VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(seller_key) DO UPDATE SET
                alpha_verified = excluded.alpha_verified,
                beta_mismatch = excluded.beta_mismatch,
                total_checks = excluded.total_checks,
                last_consolidated_at = excluded.last_consolidated_at
            """,
            [(k, a, b, n, dt.isoformat()) for k, a, b, n, dt in records],
        )
        await conn.commit()

    async def upsert_slop_fingerprint(
        self,
        *,
        simhash_64: str,
        locale: str,
        domain: str,
        seen_at: datetime,
        max_rows: int | None = 500_000,
    ) -> int:
        _ = domain
        conn = self._require_conn()
        key_i64 = _simhash_to_i64(simhash_64)
        epoch_s = _dt_to_epoch(seen_at)

        # Single O(1) point lookup determines insert vs update without scanning COUNT(*)
        existed_cur = await conn.execute(
            "SELECT 1 FROM slop_fingerprints WHERE simhash_i64 = ?",
            (key_i64,),
        )
        existed = await existed_cur.fetchone() is not None
        if existed:
            await conn.execute(
                """
                UPDATE slop_fingerprints
                SET seen_domains = seen_domains + 1, last_seen_epoch = ?
                WHERE simhash_i64 = ?
                """,
                (epoch_s, key_i64),
            )
        else:
            await conn.execute(
                """
                INSERT INTO slop_fingerprints (simhash_i64, locale, seen_domains, last_seen_epoch)
                VALUES (?, ?, 1, ?)
                """,
                (key_i64, locale, epoch_s),
            )
            self._slop_count += 1

        # Caller passing max_rows=None explicitly disables eviction; otherwise cap applies
        cap: int | None = max_rows if max_rows is not None else None

        if cap is not None:
            slack = 0 if cap <= 1_000 else min(self._limits.evict_batch_size, max(1, cap // 50))
            if self._slop_count > cap + slack:
                excess = self._slop_count - cap
                del_cur = await conn.execute(
                    """
                    DELETE FROM slop_fingerprints
                    WHERE simhash_i64 IN (
                        SELECT simhash_i64 FROM slop_fingerprints
                        ORDER BY last_seen_epoch ASC
                        LIMIT ?
                    )
                    """,
                    (excess,),
                )
                self._slop_count = max(0, self._slop_count - max(0, del_cur.rowcount))
        await conn.commit()
        return self._slop_count

    async def has_slop_fingerprint(self, simhash_64: str) -> bool:
        conn = self._require_conn()
        cursor = await conn.execute(
            "SELECT 1 FROM slop_fingerprints WHERE simhash_i64 = ?",
            (_simhash_to_i64(simhash_64),),
        )
        return await cursor.fetchone() is not None

    async def record_synonym_candidate(
        self,
        *,
        locale: str,
        colloquial_term: str,
        canonical_term: str,
        actor_hash: str,
        observed_at: datetime,
    ) -> int:
        conn = self._require_conn()
        epoch_s = _dt_to_epoch(observed_at)
        actor_id = _actor_u32(actor_hash)

        cur = await conn.execute(
            """
            SELECT distinct_actors, actor_hashes_blob, status
            FROM learned_synonym_candidates
            WHERE locale = ? AND colloquial_term = ? AND canonical_term = ?
            """,
            (locale, colloquial_term, canonical_term),
        )
        row = await cur.fetchone()
        if row is None:
            new_blob = _U32_STRUCT.pack(actor_id)
            distinct_actors = 1
            await conn.execute(
                """
                INSERT INTO learned_synonym_candidates (
                    locale, colloquial_term, canonical_term,
                    distinct_actors, actor_hashes_blob, status, updated_epoch
                ) VALUES (?, ?, ?, 1, ?, 'pending', ?)
                """,
                (locale, colloquial_term, canonical_term, new_blob, epoch_s),
            )
            self._synonym_count += 1
        elif str(row["status"]) == "promoted":
            distinct_actors = int(row["distinct_actors"])
            await conn.execute(
                """
                UPDATE learned_synonym_candidates
                SET updated_epoch = ?
                WHERE locale = ? AND colloquial_term = ? AND canonical_term = ?
                """,
                (epoch_s, locale, colloquial_term, canonical_term),
            )
        else:
            existing_blob = bytes(row["actor_hashes_blob"] or b"")
            new_blob, distinct_actors = _merge_actor_blob(existing_blob, actor_id)
            distinct_actors = max(distinct_actors, int(row["distinct_actors"]))
            await conn.execute(
                """
                UPDATE learned_synonym_candidates
                SET distinct_actors = ?, actor_hashes_blob = ?, updated_epoch = ?
                WHERE locale = ? AND colloquial_term = ? AND canonical_term = ?
                """,
                (distinct_actors, new_blob, epoch_s, locale, colloquial_term, canonical_term),
            )

        max_syn = self._limits.max_synonym_candidates
        if max_syn is not None:
            slack = 0 if max_syn <= 500 else min(self._limits.evict_batch_size, max_syn // 20)
            if self._synonym_count > max_syn + slack:
                excess = self._synonym_count - max_syn
                del_cur = await conn.execute(
                    """
                    DELETE FROM learned_synonym_candidates
                    WHERE (locale, colloquial_term, canonical_term) IN (
                        SELECT locale, colloquial_term, canonical_term
                        FROM learned_synonym_candidates
                        WHERE status = 'pending'
                        ORDER BY distinct_actors ASC, updated_epoch ASC
                        LIMIT ?
                    )
                    """,
                    (excess,),
                )
                self._synonym_count = max(0, self._synonym_count - max(0, del_cur.rowcount))

        await conn.commit()
        return distinct_actors

    async def promote_quorum_synonyms(
        self, *, min_distinct_actors: int = 5
    ) -> list[dict[str, Any]]:
        conn = self._require_conn()
        cursor = await conn.execute(
            """
            SELECT locale, colloquial_term, canonical_term, distinct_actors
            FROM learned_synonym_candidates
            WHERE status = 'pending' AND distinct_actors >= ?
            """,
            (min_distinct_actors,),
        )
        rows = await cursor.fetchall()
        promoted: list[dict[str, Any]] = []
        for row in rows:
            item = {
                "locale": str(row["locale"]),
                "colloquial_term": str(row["colloquial_term"]),
                "canonical_term": str(row["canonical_term"]),
                "distinct_actors": int(row["distinct_actors"]),
            }
            promoted.append(item)
        if promoted:
            # Wipe actor_hashes_blob on promotion -> 0 bytes actor overhead retained
            await conn.executemany(
                """
                UPDATE learned_synonym_candidates
                SET status = 'promoted', actor_hashes_blob = X''
                WHERE locale = ? AND colloquial_term = ? AND canonical_term = ?
                """,
                [(p["locale"], p["colloquial_term"], p["canonical_term"]) for p in promoted],
            )
            await conn.commit()
        return promoted

    async def get_price_sketch(self, locale: str, category: str) -> LogQuantileSketch | None:
        """Load the compact (~1-2 KB) streaming price quantile sketch for a category."""
        conn = self._require_conn()
        cur = await conn.execute(
            """
            SELECT sketch_blob FROM category_price_sketches
            WHERE locale = ? AND category = ?
            """,
            (locale.strip().lower(), category.strip().lower()),
        )
        row = await cur.fetchone()
        if row is None:
            return None
        return LogQuantileSketch.from_bytes(bytes(row["sketch_blob"]))

    async def upsert_price_sketch(
        self,
        *,
        locale: str,
        category: str,
        sketch: LogQuantileSketch,
        updated_at: datetime | None = None,
    ) -> None:
        """Persist a streaming price quantile sketch in WITHOUT ROWID binary format."""
        conn = self._require_conn()
        epoch_s = _dt_to_epoch(updated_at or datetime.now(UTC))
        await conn.execute(
            """
            INSERT INTO category_price_sketches (locale, category, sketch_blob, updated_epoch)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(locale, category) DO UPDATE SET
                sketch_blob = excluded.sketch_blob,
                updated_epoch = excluded.updated_epoch
            """,
            (locale.strip().lower(), category.strip().lower(), sketch.to_bytes(), epoch_s),
        )
        await conn.commit()

    async def get_storage_stats(self) -> dict[str, int]:
        conn = self._require_conn()
        stats: dict[str, int] = {}
        table_queries = (
            ("ephemeral_events", "SELECT COUNT(*) FROM ephemeral_events"),
            ("seller_trust_compact", "SELECT COUNT(*) FROM seller_trust_compact"),
            ("slop_fingerprints", "SELECT COUNT(*) FROM slop_fingerprints"),
            ("learned_synonym_candidates", "SELECT COUNT(*) FROM learned_synonym_candidates"),
            ("category_price_sketches", "SELECT COUNT(*) FROM category_price_sketches"),
        )
        for table, sql in table_queries:
            cur = await conn.execute(sql)
            row = await cur.fetchone()
            stats[table] = int(row[0]) if row is not None else 0
        stats["db_bytes"] = self._db_path.stat().st_size if self._db_path.is_file() else 0
        return stats
