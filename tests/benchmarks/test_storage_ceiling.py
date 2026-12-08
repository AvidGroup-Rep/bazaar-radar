"""Storage-ceiling (< 100 MB) and latency-budget benchmark gates (TRD Section 5)."""

from __future__ import annotations

import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

from bazaar_radar.evidence.anti_slop import AntiSlopEngine, DocumentInput
from bazaar_radar.evidence.prov_receipt import (
    generate_ed25519_keypair,
    sign_decision_receipt,
    verify_decision_receipt,
)
from bazaar_radar.linter.models import FeedItemInput
from bazaar_radar.linter.rules import lint_feed
from bazaar_radar.memory.bayesian_trust import update_seller_trust
from bazaar_radar.memory.sleep_consolidator import SleepTimeConsolidator
from bazaar_radar.memory.sqlite_store import SqliteCompactMemoryStore
from bazaar_radar.models import NormalizedMoney
from bazaar_radar.normalizer.engine import normalize_query


def _p95_ms(samples_s: list[float]) -> float:
    ordered = sorted(samples_s)
    idx = min(len(ordered) - 1, int(0.95 * len(ordered)))
    return ordered[idx] * 1000.0


async def test_storage_ceiling_under_100mb(tmp_path: Path) -> None:
    """Simulate high-scale consolidation cycles and assert bounded DB size << 100 MB."""
    db_file = tmp_path / "compact_brain.db"
    store = SqliteCompactMemoryStore(db_file)
    await store.initialize()
    try:
        base = datetime(2026, 6, 1, 0, 0, tzinfo=UTC)
        # Simulate 500 sellers + 1,000 slop fingerprints + ephemeral events purged after 48h
        for i in range(500):
            await store.upsert_seller_trust(
                seller_key=f"seller-{i}",
                alpha_verified=12.0,
                beta_mismatch=2.0,
                total_checks=100,
                last_consolidated_at=base,
            )
        for i in range(1000):
            await store.upsert_slop_fingerprint(
                simhash_64=f"{i:016x}",
                locale="en",
                domain="spam.example",
                seen_at=base + timedelta(seconds=i),
                max_rows=500_000,
            )
        for i in range(200):
            await store.add_ephemeral_event(
                event_type="seller_check",
                locale="en",
                actor_hash=f"actor-{i % 20}",
                payload={"seller_key": f"seller-{i % 50}", "matched": True},
                observed_at=base,
                expires_at=base + timedelta(hours=48),
            )

        consolidator = SleepTimeConsolidator(store)
        await consolidator.run_once(now=base + timedelta(hours=1))
        purged = await store.purge_expired_events(now=base + timedelta(hours=49))
        assert purged == 200

        stats = await store.get_storage_stats()
        assert stats["ephemeral_events"] == 0
        assert stats["seller_trust_compact"] == 500
        assert stats["slop_fingerprints"] == 1000

        # Extrapolate 500k slop rows + 100k sellers linearly from measured bytes/row
        db_bytes = stats["db_bytes"]
        assert db_bytes < 50 * 1024 * 1024  # < 50 MB target (< 100 MB hard fail)
        # Bytes per compacted record stays compact (~100-200 bytes)
        projected_500k_mb = (db_bytes / 1500.0) * 500_000 / (1024 * 1024)
        assert projected_500k_mb < 100.0
    finally:
        await store.close()


def test_latency_budgets() -> None:
    """Verify TRD Section 5 deterministic hot-path p95 latency ceilings."""
    # Warm up LRU caches
    normalize_query("شارژر فست شارژ تایپ سی ۲.۵ میلیون تومان", locale="fa")
    engine = AntiSlopEngine(locale="en")
    priv, pub = generate_ed25519_keypair()
    now = datetime(2026, 6, 1, 12, 0, tzinfo=UTC)

    # 1. Normalization + currency parse: p95 < 2 ms
    norm_times: list[float] = []
    for _ in range(50):
        t0 = time.perf_counter()
        normalize_query("شارژر فست شارژ تایپ سی ۲.۵ میلیون تومان", locale="fa")
        norm_times.append(time.perf_counter() - t0)
    assert _p95_ms(norm_times) < 2.0

    # 2. Anti-slop SimHash + LSH over a 20-doc batch: p95 < 5 ms
    docs_20 = [
        DocumentInput(
            doc_id=f"doc-{i}",
            text=(
                f"Review {i}: 65W GaN USB-C charger tested with laptop load "
                f"measured stable output and thermal performance in bench run {i}."
            ),
        )
        for i in range(20)
    ]
    slop_times: list[float] = []
    for _ in range(30):
        t0 = time.perf_counter()
        res = engine.deduplicate_and_score(docs_20)
        assert len(res.documents) == 20
        slop_times.append(time.perf_counter() - t0)
    assert _p95_ms(slop_times) < 5.0

    # 3. Bayesian seller trust update: p95 < 1 ms
    bayes_times: list[float] = []
    state = None
    for _ in range(50):
        t0 = time.perf_counter()
        state = update_seller_trust(state, seller_key="s1", matched=True, observed_at=now)
        bayes_times.append(time.perf_counter() - t0)
    assert _p95_ms(bayes_times) < 1.0

    # 4. Ed25519 receipt sign + verify: p95 < 1 ms
    money = NormalizedMoney(
        amount_minor=1_500_000, currency="IRT", original_text="1.5m", confidence=0.98
    )
    crypto_times: list[float] = []
    for _ in range(30):
        t0 = time.perf_counter()
        rcpt = sign_decision_receipt(
            receipt_id="r1",
            locale="fa",
            seller_key="s1",
            variant_id="v1",
            price=money,
            claims=[],
            why_not=[],
            commercial_disclosure={"sponsored": False},
            checked_at=now,
            private_key_b64=priv,
        )
        assert verify_decision_receipt(rcpt, pub)
        crypto_times.append(time.perf_counter() - t0)
    assert _p95_ms(crypto_times) < 1.0

    # 5. Deterministic lint of 100-item feed: p95 < 120 ms
    items = [
        FeedItemInput(
            item_id=f"item-{i}",
            title="Anker 65W USB-C Charger",
            category="charger",
            price=3900 if i != 50 else 39000,
            attributes={"wattage_w": 65, "port_type": "usb_c"},
        )
        for i in range(100)
    ]
    lint_times: list[float] = []
    for _ in range(15):
        t0 = time.perf_counter()
        report = lint_feed(items, locale="en")
        assert report.error_count == 1
        lint_times.append(time.perf_counter() - t0)
    assert _p95_ms(lint_times) < 120.0
