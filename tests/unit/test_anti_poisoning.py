"""Tests for Anti-Poisoning Quorum >= 5, 48h TTL purge, LRU slop cap, and DSPy Gate."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

from bazaar_radar.memory.dspy_optimizer import DspyPromptOptimizer
from bazaar_radar.memory.ephemeral_buffer import EphemeralBuffer
from bazaar_radar.memory.rolling_bloom import RollingSlopIndex
from bazaar_radar.memory.sleep_consolidator import SleepTimeConsolidator
from bazaar_radar.memory.sqlite_store import SqliteCompactMemoryStore


async def test_anti_poisoning_quorum_blocks_single_actor_spam(tmp_path: Path) -> None:
    store = SqliteCompactMemoryStore(tmp_path / "brain.db")
    await store.initialize()
    try:
        buf = EphemeralBuffer(store, ttl_hours=48)
        now = datetime(2026, 6, 1, 12, 0, tzinfo=UTC)

        # Single attacker sends the same poisoned synonym 20 times -> distinct_actors == 1
        for _ in range(20):
            await buf.record_event(
                event_type="synonym_candidate",
                locale="en",
                session_id="attacker-session-1",
                payload={"colloquial_term": "cheap fake", "canonical_term": "genuine_oem"},
                observed_at=now,
            )

        # 5 distinct legitimate sessions report a real colloquial synonym
        for idx in range(5):
            await buf.record_event(
                event_type="synonym_candidate",
                locale="en",
                session_id=f"user-session-{idx}",
                payload={"colloquial_term": "gan brick", "canonical_term": "charger"},
                observed_at=now,
            )

        # Also add an expired event (50h old) that must be hard-purged
        await buf.record_event(
            event_type="seller_check",
            locale="en",
            session_id="old-user",
            payload={"seller_key": "seller-old", "matched": True},
            observed_at=now - timedelta(hours=50),
        )

        consolidator = SleepTimeConsolidator(store, min_distinct_actors=5)
        report = await consolidator.run_once(now=now)

        assert report.expired_events_purged == 1
        promoted_terms = {p["colloquial_term"] for p in report.synonyms_promoted}
        assert "gan brick" in promoted_terms
        assert "cheap fake" not in promoted_terms
    finally:
        await store.close()


async def test_rolling_slop_index_enforces_lru_cap(tmp_path: Path) -> None:
    store = SqliteCompactMemoryStore(tmp_path / "slop.db")
    await store.initialize()
    try:
        idx = RollingSlopIndex(store, max_rows=5)
        base = datetime(2026, 6, 1, 0, 0, tzinfo=UTC)
        for i in range(8):
            count = await idx.record(
                simhash_64=f"{i:016x}",
                locale="en",
                seen_at=base + timedelta(minutes=i),
            )
            assert count <= 5

        # Oldest 3 entries (0, 1, 2) evicted; newest 5 (3..7) retained
        assert await idx.contains(f"{0:016x}") is False
        assert await idx.contains(f"{7:016x}") is True
    finally:
        await store.close()


def test_dspy_optimizer_rejects_biased_and_persists_last_3_versions(tmp_path: Path) -> None:
    artifacts_dir = tmp_path / "dspy_artifacts"
    opt = DspyPromptOptimizer(min_improvement=0.02, artifacts_dir=artifacts_dir, max_versions=3)
    rejected = opt.evaluate_and_gate(
        baseline_evaluator=lambda: 0.85,
        candidate_evaluator=lambda: 0.92,
        zero_bias_check=lambda: False,
        candidate_artifact={"prompt": "biased"},
    )
    assert rejected.activated is False
    assert rejected.zero_bias_passed is False
    assert rejected.artifact_path is None
    assert opt.list_versions() == []

    # Activate 5 candidates -> only the newest 3 JSON artifacts are retained
    last_path: str | None = None
    for idx in range(5):
        candidate_score = min(0.99, 0.88 + idx * 0.01)

        def _eval_candidate(score: float = candidate_score) -> float:
            return score

        accepted = opt.evaluate_and_gate(
            baseline_evaluator=lambda: 0.85,
            candidate_evaluator=_eval_candidate,
            zero_bias_check=lambda: True,
            candidate_artifact={"version_seq": idx, "prompt": f"calibrated-v{idx}"},
        )
        assert accepted.activated is True
        assert accepted.zero_bias_passed is True
        assert accepted.artifact_path is not None
        last_path = accepted.artifact_path

    versions = opt.list_versions()
    assert len(versions) == 3
    assert last_path is not None and Path(last_path).is_file()
