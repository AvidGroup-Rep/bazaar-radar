"""Pre-release verification, clean-wheel smoke check, and CPU/RAM/concurrency profiler."""

from __future__ import annotations

import argparse
import asyncio
import cProfile
import io
import json
import os
import pstats
import shutil
import subprocess
import sys
import tempfile
import time
import tracemalloc
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx

from bazaar_radar.evidence.anti_slop import AntiSlopEngine, DocumentInput
from bazaar_radar.linter.models import FeedItemInput
from bazaar_radar.linter.rules import lint_feed
from bazaar_radar.memory.sleep_consolidator import SleepTimeConsolidator
from bazaar_radar.memory.sqlite_store import SqliteCompactMemoryStore
from bazaar_radar.web_api.app import create_app

REPO_ROOT = Path(__file__).resolve().parent.parent


def _run_cmd(cmd: list[str], *, cwd: Path = REPO_ROOT, label: str) -> None:
    t0 = time.perf_counter()
    proc = subprocess.run(  # noqa: S603
        cmd, cwd=cwd, capture_output=True, text=True, check=False
    )
    dt = time.perf_counter() - t0
    if proc.returncode != 0:
        print(f"[FAIL] {label} ({dt:.2f}s)")
        if proc.stdout:
            print(proc.stdout[-2000:])
        if proc.stderr:
            print(proc.stderr[-2000:])
        raise SystemExit(proc.returncode)
    print(f"[PASS] {label} ({dt:.2f}s)")


def _profile_sync(
    name: str,
    fn: Callable[[], Any],
    *,
    budget_ms: float,
) -> dict[str, Any]:
    """Measure clean wall latency, then capture cProfile hotspots and tracemalloc peak RAM."""
    t0 = time.perf_counter()
    fn()
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    tracemalloc.start()
    pr = cProfile.Profile()
    pr.enable()
    fn()
    pr.disable()
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    stream = io.StringIO()
    stats = pstats.Stats(pr, stream=stream).sort_stats("cumtime")
    stats.print_stats(5)
    top_lines = [
        line.strip()
        for line in stream.getvalue().splitlines()
        if line.strip() and not line.strip().startswith(("ncalls", "Ordered by", "List reduced"))
    ][-5:]

    peak_mib = peak_bytes / (1024 * 1024)
    passed = elapsed_ms <= budget_ms
    status = "PASS" if passed else "SLOW"
    print(
        f"[{status}] {name}: {elapsed_ms:.2f} ms (budget <= {budget_ms:.0f} ms) | "
        f"peak RAM: {peak_mib:.2f} MiB"
    )
    for line in top_lines[:3]:
        print(f"       hotspot: {line}")
    return {
        "name": name,
        "elapsed_ms": round(elapsed_ms, 2),
        "budget_ms": budget_ms,
        "peak_mib": round(peak_mib, 2),
        "passed": passed,
        "hotspots": top_lines[:3],
    }


def _bench_linter_5k() -> dict[str, Any]:
    now = datetime.now(UTC)
    items = [
        FeedItemInput(
            item_id=f"fa-item-{i}",
            title=f"شارژر فست شارژ تایپ سی مدل {i}",
            category="charger",
            price=2_500_000 if i % 50 != 0 else 25_000_000,
            currency="IRT",
            attributes={"wattage_w": 65, "port_type": "USB-C"} if i % 20 != 0 else {},
            observed_at=now - timedelta(hours=2 if i % 10 else 48),
        )
        for i in range(5_000)
    ]
    return _profile_sync(
        "Linter 5,000-item FA feed",
        lambda: lint_feed(items, locale="fa", now=now),
        budget_ms=1500.0,
    )


def _bench_antislop_250() -> dict[str, Any]:
    engine = AntiSlopEngine(locale="fa")
    base_texts = [
        "شارژر دیواری ۶۵ وات گان دو پورت تایپ سی با خروجی پایدار و دمای پایین برای لپ‌تاپ و گوشی.",
        "بهترین قیمت خرید فوری با تخفیف استثنایی همین حالا سفارش دهید ارسال رایگان سراسر کشور!",
        "بررسی تخصصی پاوربانک ۲۰۰۰۰ میلی‌آمپر با پشتیبانی PD و نکته منفی وزن نسبتا زیاد در سفر.",
        "مقایسه ایرفرایر بدون روغن ۵ لیتری با سبد نچسب و مصرف برق ۱۸۰۰ وات برای استفاده خانگی.",
        "گزارش خریداران واقعی درباره دوام باتری و کیفیت ساخت کابل شارژ بافته شده ۲ متری.",
    ]
    docs = [
        DocumentInput(
            doc_id=f"doc-{i}",
            text=f"{base_texts[i % len(base_texts)]} نسخه {i % 25} کد {i}",
            domain=f"site-{i % 15}.example",
        )
        for i in range(250)
    ]
    return _profile_sync(
        "Anti-Slop SimHash+MinHashLSH (250 docs)",
        lambda: engine.deduplicate_and_score(docs),
        budget_ms=250.0,
    )


async def _bench_async_api_concurrency() -> dict[str, Any]:
    app = create_app(catalog_provider=None, source_providers=[])
    sample_lint = {
        "locale": "fa",
        "max_price_age_hours": 24,
        "check_destination": False,
        "items": [
            {
                "item_id": f"c-{i}",
                "title": "شارژر فست شارژ ۶۵ وات",
                "category": "charger",
                "price": 2_200_000,
                "currency": "IRT",
                "attributes": {"wattage_w": 65, "port_type": "USB-C"},
            }
            for i in range(25)
        ],
    }
    mcp_payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": "bazaar_normalize_query",
            "arguments": {"query": "شارژر فست شارژ زیر ۲.۵ میلیون تومان", "locale": "fa"},
        },
    }

    latencies_ms: list[float] = []
    errors = 0

    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://testserver",
        ) as client,
    ):

        async def _call(idx: int) -> None:
            nonlocal errors
            t0 = time.perf_counter()
            if idx % 3 == 0:
                resp = await client.post("/api/v1/lint", json=sample_lint)
            elif idx % 3 == 1:
                resp = await client.post(
                    "/mcp/",
                    headers={"Accept": "application/json, text/event-stream"},
                    json=mcp_payload,
                )
            else:
                resp = await client.get("/linter")
            dt = (time.perf_counter() - t0) * 1000.0
            latencies_ms.append(dt)
            if resp.status_code != 200:
                errors += 1

        # Warm up 1 request per route, then run uninstrumented 60x burst
        await _call(0)
        await _call(1)
        await _call(2)
        latencies_ms.clear()

        t_wall = time.perf_counter()
        await asyncio.gather(*(_call(i) for i in range(60)))
        wall_ms = (time.perf_counter() - t_wall) * 1000.0

        tracemalloc.start()
        await asyncio.gather(*(_call(i) for i in range(15)))
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()

    latencies_ms = latencies_ms[:60]
    latencies_ms.sort()
    p50 = latencies_ms[len(latencies_ms) // 2]
    p95 = latencies_ms[int(len(latencies_ms) * 0.95) - 1]
    p99 = latencies_ms[-1]
    peak_mib = peak_bytes / (1024 * 1024)
    passed = errors == 0 and p95 <= 500.0
    status = "PASS" if passed else "FAIL"
    print(
        f"[{status}] Async API/MCP 60x concurrent burst: wall={wall_ms:.1f}ms | "
        f"p50={p50:.1f}ms p95={p95:.1f}ms p99={p99:.1f}ms | errors={errors} | "
        f"peak RAM={peak_mib:.2f} MiB"
    )
    return {
        "name": "Async API/MCP 60x concurrent burst",
        "wall_ms": round(wall_ms, 2),
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "p99_ms": round(p99, 2),
        "errors": errors,
        "peak_mib": round(peak_mib, 2),
        "passed": passed,
    }


async def _bench_sqlite_consolidation_10k() -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmp:
        db_path = Path(tmp) / "preflight_brain.sqlite3"
        store = SqliteCompactMemoryStore(db_path)
        await store.initialize()
        try:
            now = datetime.now(UTC)
            exp_past = now - timedelta(hours=1)
            exp_future = now + timedelta(hours=24)

            tracemalloc.start()
            t0 = time.perf_counter()
            for i in range(10_000):
                await store.add_ephemeral_event(
                    event_type="destination_check" if i % 4 else "synonym_signal",
                    locale="fa",
                    actor_hash=f"actor-hash-{i % 12:04d}",
                    payload=(
                        {"seller_key": f"seller-{i % 200}", "matched": (i % 7 != 0)}
                        if i % 4
                        else {"colloquial_term": "پاور", "canonical_term": "power_bank"}
                    ),
                    observed_at=now,
                    expires_at=exp_past if i % 5 == 0 else exp_future,
                )
            ingest_ms = (time.perf_counter() - t0) * 1000.0

            consolidator = SleepTimeConsolidator(store)
            t1 = time.perf_counter()
            report = await consolidator.run_once(now=now, batch_limit=10_000)
            consolidate_ms = (time.perf_counter() - t1) * 1000.0
            stats = await store.get_storage_stats()
        finally:
            await store.close()
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        db_mib = stats["db_bytes"] / (1024 * 1024)
        peak_mib = peak_bytes / (1024 * 1024)
        passed = db_mib < 50.0 and consolidate_ms <= 5000.0
        status = "PASS" if passed else "SLOW"
        print(
            f"[{status}] SQLite 10k events ingest+consolidate: ingest={ingest_ms:.1f}ms | "
            f"consolidate={consolidate_ms:.1f}ms | processed={report.events_processed} | "
            f"db={db_mib:.2f} MiB | peak RAM={peak_mib:.2f} MiB"
        )
        return {
            "name": "SQLite 10k events ingest+consolidate",
            "ingest_ms": round(ingest_ms, 2),
            "consolidate_ms": round(consolidate_ms, 2),
            "processed_events": report.events_processed,
            "db_mib": round(db_mib, 2),
            "peak_mib": round(peak_mib, 2),
            "passed": passed,
        }


def _smoke_test_clean_wheel() -> None:
    """Build wheel and run CLI from an isolated empty temp dir to prove bundled locales work."""
    dist_dir = REPO_ROOT / "dist"
    if dist_dir.exists():
        shutil.rmtree(dist_dir)
    _run_cmd(["uv", "build", "--wheel"], label="Build Python wheel (uv build)")
    wheels = sorted(dist_dir.glob("*.whl"))
    if not wheels:
        raise SystemExit("No wheel produced in dist/")
    wheel_path = wheels[-1]

    with tempfile.TemporaryDirectory() as isolated_cwd:
        _run_cmd(
            [
                "uvx",
                "--no-cache",
                "--from",
                str(wheel_path),
                "bazaar-radar",
                "normalize",
                "شارژر فست شارژ ۶۵ وات تا ۲.۵ میلیون تومان",
                "--lang",
                "fa",
            ],
            cwd=Path(isolated_cwd),
            label="Isolated wheel smoke test (fa normalize via uvx)",
        )
        _run_cmd(
            [
                "uvx",
                "--no-cache",
                "--from",
                str(wheel_path),
                "bazaar-radar",
                "normalize",
                "Fast charge USB-C adapter under $40",
                "--lang",
                "en",
            ],
            cwd=Path(isolated_cwd),
            label="Isolated wheel smoke test (en normalize via uvx)",
        )
    shutil.rmtree(dist_dir, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Bazaar Radar pre-release & bottleneck suite.")
    parser.add_argument(
        "--bench-only",
        action="store_true",
        help="Run only CPU/RAM/concurrency bottleneck profilers.",
    )
    parser.add_argument(
        "--skip-ts",
        action="store_true",
        help="Skip packages/mcp-ts-bridge npm build check.",
    )
    args = parser.parse_args()

    if not args.bench_only:
        _run_cmd(["uv", "run", "ruff", "check", "."], label="Ruff lint")
        _run_cmd(["uv", "run", "mypy", "--strict", "src", "tests"], label="Mypy strict")
        _run_cmd(["uv", "run", "bandit", "-r", "src", "-q"], label="Bandit security")
        _run_cmd(["uv", "run", "pytest", "-q", "--durations=10"], label="Full pytest suite")
        env = os.environ.copy()
        env["HYPOTHESIS_MAX_EXAMPLES"] = "500"
        _run_cmd(
            [
                "uv",
                "run",
                "pytest",
                "tests/unit/test_currency_props.py",
                "tests/unit/test_normalizer.py",
                "-q",
            ],
            label="Deep property/normalizer verification",
        )
        _smoke_test_clean_wheel()
        if not args.skip_ts:
            npm_bin = shutil.which("npm")
            if npm_bin is not None:
                ts_dir = REPO_ROOT / "packages" / "mcp-ts-bridge"
                _run_cmd([npm_bin, "run", "build"], cwd=ts_dir, label="TypeScript MCP bridge build")

    results = [
        _bench_linter_5k(),
        _bench_antislop_250(),
        asyncio.run(_bench_async_api_concurrency()),
        asyncio.run(_bench_sqlite_consolidation_10k()),
    ]
    print("\n--- PREFLIGHT BENCHMARK JSON ---")
    print(json.dumps(results, indent=2))
    return 0 if all(r["passed"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
