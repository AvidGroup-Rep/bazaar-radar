"""SQLite 3 WAL implementation of ICompactMemoryStore enforcing bounded compact storage."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from types import TracebackType
from typing import Any, Self

import aiosqlite

_SCHEMA_SQL = """
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;
PRAGMA auto_vacuum = INCREMENTAL;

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
);

CREATE TABLE IF NOT EXISTS slop_fingerprints (
    simhash_64 TEXT PRIMARY KEY,
    locale TEXT NOT NULL,
    seen_domains INTEGER NOT NULL DEFAULT 1,
    last_seen_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_slop_last_seen ON slop_fingerprints (last_seen_at);

CREATE TABLE IF NOT EXISTS learned_synonym_candidates (
    locale TEXT NOT NULL,
    colloquial_term TEXT NOT NULL,
    canonical_term TEXT NOT NULL,
    distinct_actors INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'pending',
    updated_at TEXT NOT NULL,
    PRIMARY KEY (locale, colloquial_term, canonical_term)
);

CREATE TABLE IF NOT EXISTS synonym_candidate_actors (
    locale TEXT NOT NULL,
    colloquial_term TEXT NOT NULL,
    canonical_term TEXT NOT NULL,
    actor_hash TEXT NOT NULL,
    PRIMARY KEY (locale, colloquial_term, canonical_term, actor_hash)
);
"""


class SqliteCompactMemoryStore:
    """Async SQLite WAL store implementing ICompactMemoryStore with hard LRU & TTL bounds."""

    def __init__(self, db_path: Path | str) -> None:
        self._db_path = Path(db_path)
        self._conn: aiosqlite.Connection | None = None

    @property
    def db_path(self) -> Path:
        return self._db_path

    async def initialize(self) -> None:
        if self._db_path != Path(":memory:"):
            self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = await aiosqlite.connect(str(self._db_path))
        self._conn.row_factory = aiosqlite.Row
        await self._conn.executescript(_SCHEMA_SQL)
        await self._conn.commit()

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
        await conn.commit()
        await conn.execute("PRAGMA incremental_vacuum;")
        return int(cursor.rowcount)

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

    async def upsert_slop_fingerprint(
        self,
        *,
        simhash_64: str,
        locale: str,
        domain: str,
        seen_at: datetime,
        max_rows: int = 500_000,
    ) -> int:
        _ = domain
        conn = self._require_conn()
        await conn.execute(
            """
            INSERT INTO slop_fingerprints (simhash_64, locale, seen_domains, last_seen_at)
            VALUES (?, ?, 1, ?)
            ON CONFLICT(simhash_64) DO UPDATE SET
                seen_domains = seen_domains + 1,
                last_seen_at = excluded.last_seen_at
            """,
            (simhash_64, locale, seen_at.isoformat()),
        )
        cur_count = await conn.execute("SELECT COUNT(*) FROM slop_fingerprints")
        row = await cur_count.fetchone()
        total = int(row[0]) if row is not None else 0
        if total > max_rows:
            excess = total - max_rows
            await conn.execute(
                """
                DELETE FROM slop_fingerprints
                WHERE simhash_64 IN (
                    SELECT simhash_64 FROM slop_fingerprints
                    ORDER BY last_seen_at ASC
                    LIMIT ?
                )
                """,
                (excess,),
            )
            total = max_rows
        await conn.commit()
        return total

    async def has_slop_fingerprint(self, simhash_64: str) -> bool:
        conn = self._require_conn()
        cursor = await conn.execute(
            "SELECT 1 FROM slop_fingerprints WHERE simhash_64 = ?",
            (simhash_64,),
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
        await conn.execute(
            """
            INSERT OR IGNORE INTO synonym_candidate_actors (
                locale, colloquial_term, canonical_term, actor_hash
            ) VALUES (?, ?, ?, ?)
            """,
            (locale, colloquial_term, canonical_term, actor_hash),
        )
        cur = await conn.execute(
            """
            SELECT COUNT(*) FROM synonym_candidate_actors
            WHERE locale = ? AND colloquial_term = ? AND canonical_term = ?
            """,
            (locale, colloquial_term, canonical_term),
        )
        row = await cur.fetchone()
        distinct_actors = int(row[0]) if row is not None else 0
        await conn.execute(
            """
            INSERT INTO learned_synonym_candidates (
                locale, colloquial_term, canonical_term, distinct_actors, status, updated_at
            ) VALUES (?, ?, ?, ?, 'pending', ?)
            ON CONFLICT(locale, colloquial_term, canonical_term) DO UPDATE SET
                distinct_actors = excluded.distinct_actors,
                updated_at = excluded.updated_at
            """,
            (locale, colloquial_term, canonical_term, distinct_actors, observed_at.isoformat()),
        )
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
            await conn.execute(
                """
                UPDATE learned_synonym_candidates
                SET status = 'promoted'
                WHERE locale = ? AND colloquial_term = ? AND canonical_term = ?
                """,
                (item["locale"], item["colloquial_term"], item["canonical_term"]),
            )
        await conn.commit()
        return promoted

    async def get_storage_stats(self) -> dict[str, int]:
        conn = self._require_conn()
        stats: dict[str, int] = {}
        table_queries = (
            ("ephemeral_events", "SELECT COUNT(*) FROM ephemeral_events"),
            ("seller_trust_compact", "SELECT COUNT(*) FROM seller_trust_compact"),
            ("slop_fingerprints", "SELECT COUNT(*) FROM slop_fingerprints"),
            ("learned_synonym_candidates", "SELECT COUNT(*) FROM learned_synonym_candidates"),
        )
        for table, sql in table_queries:
            cur = await conn.execute(sql)
            row = await cur.fetchone()
            stats[table] = int(row[0]) if row is not None else 0
        stats["db_bytes"] = self._db_path.stat().st_size if self._db_path.is_file() else 0
        return stats
