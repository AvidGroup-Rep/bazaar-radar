"""Unit tests for v0.7.0 SafeFetcher: HTTP/2 reuse, 400KB cap, singleflight, tables & cooldown."""

from __future__ import annotations

import asyncio
import time

import httpx
import pytest

from bazaar_radar.errors import BazaarRadarError
from bazaar_radar.evidence.fetcher import SafeFetcher
from bazaar_radar.evidence.ssrf_guard import SSRFGuard


def _public_guard() -> SSRFGuard:
    return SSRFGuard(resolver=lambda host, port: ["93.184.216.34"])


async def test_singleflight_and_url_cache_dedup_variants() -> None:
    hits = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal hits
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        hits += 1
        await asyncio.sleep(0.02)
        return httpx.Response(
            200,
            text=(
                "<html><body><article><p>Anker 65W GaN Charger official product specs.</p>"
                "</article></body></html>"
            ),
            headers={"content-type": "text/html; charset=utf-8"},
        )

    async with SafeFetcher(
        ssrf_guard=_public_guard(),
        per_domain_min_interval_s=0.0,
        transport=httpx.MockTransport(handler),
    ) as fetcher:
        # 8 concurrent variant URLs differing only by #fragment hit network ONCE
        docs = await asyncio.gather(
            *(fetcher.fetch(f"https://shop.example/p/anker-65w#color-{i}") for i in range(8))
        )
        assert len(docs) == 8
        assert hits == 1
        assert all("Anker 65W" in d.extracted_text for d in docs)

        # Subsequent sequential call also hits bounded 15m cache (0 extra hits)
        cached_doc = await fetcher.fetch("https://shop.example/p/anker-65w")
        assert cached_doc.status_code == 200
        assert hits == 1


async def test_streaming_body_cap_and_binary_rejection() -> None:
    huge_body = "<html><body><p>" + ("A" * 120_000) + "</p></body></html>"

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        if request.url.path.endswith(".pdf"):
            return httpx.Response(
                200,
                content=b"%PDF-1.7 binary payload",
                headers={"content-type": "application/pdf"},
            )
        return httpx.Response(
            200,
            text=huge_body,
            headers={"content-type": "text/html"},
        )

    async with SafeFetcher(
        ssrf_guard=_public_guard(),
        per_domain_min_interval_s=0.0,
        max_response_bytes=32_768,
        transport=httpx.MockTransport(handler),
    ) as fetcher:
        with pytest.raises(BazaarRadarError) as pdf_exc:
            await fetcher.fetch("https://shop.example/manual.pdf")
        assert pdf_exc.value.problem.status == 415

        doc = await fetcher.fetch("https://shop.example/huge-page")
        assert len(doc.raw_html.encode("utf-8")) <= 32_768


async def test_domain_cooldown_fast_fails_on_429_captcha_and_double_403() -> None:
    network_calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal network_calls
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        network_calls += 1
        host = request.url.host
        if host == "ratelimited.example":
            return httpx.Response(429, text="Too Many Requests")
        if host == "captcha.example":
            return httpx.Response(
                200,
                text=(
                    "<html><body><div class='cf-turnstile'>Verify you are human</div>"
                    "</body></html>"
                ),
                headers={"content-type": "text/html"},
            )
        return httpx.Response(403, text="<html><body>Forbidden</body></html>")

    async with SafeFetcher(
        ssrf_guard=_public_guard(),
        per_domain_min_interval_s=0.0,
        domain_cooldown_s=60.0,
        url_cache_max_entries=0,
        transport=httpx.MockTransport(handler),
    ) as fetcher:
        # 1. HTTP 429 trips cooldown immediately; second call makes 0 network requests in < 1ms
        with pytest.raises(BazaarRadarError) as exc_429:
            await fetcher.fetch("https://ratelimited.example/item-1")
        assert "429" in str(exc_429.value.problem.status)
        calls_after_first = network_calls

        t0 = time.perf_counter()
        with pytest.raises(BazaarRadarError) as exc_cd:
            await fetcher.fetch("https://ratelimited.example/item-2")
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        assert exc_cd.value.problem.status == 429
        assert network_calls == calls_after_first
        assert elapsed_ms < 5.0

        # 2. CAPTCHA page trips cooldown without attempting bypass
        with pytest.raises(BazaarRadarError) as exc_cap:
            await fetcher.fetch("https://captcha.example/product")
        assert exc_cap.value.problem.status == 403
        calls_after_cap = network_calls
        with pytest.raises(BazaarRadarError):
            await fetcher.fetch("https://captcha.example/product-2")
        assert network_calls == calls_after_cap

        # 3. Two consecutive 403s trip cooldown for the 3rd request
        doc1 = await fetcher.fetch("https://forbidden.example/p1")
        doc2 = await fetcher.fetch("https://forbidden.example/p2")
        assert doc1.status_code == 403 and doc2.status_code == 403
        calls_after_403 = network_calls
        with pytest.raises(BazaarRadarError) as exc_403_cd:
            await fetcher.fetch("https://forbidden.example/p3")
        assert exc_403_cd.value.problem.status == 429
        assert network_calls == calls_after_403


async def test_markdown_table_extraction_and_concurrent_rate_slot_ordering() -> None:
    timestamps: list[float] = []
    html_with_table = """
    <html><body><article>
      <h1>Anker 735 Charger (Nano II 65W)</h1>
      <p>Compact three-port fast wall charger with GaN II technology.</p>
      <table>
        <tr><th>Specification</th><th>Value</th></tr>
        <tr><td>Output Power</td><td>65W Max</td></tr>
        <tr><td>Ports</td><td>2x USB-C, 1x USB-A</td></tr>
      </table>
    </article></body></html>
    """

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        timestamps.append(time.monotonic())
        return httpx.Response(200, text=html_with_table, headers={"content-type": "text/html"})

    async with SafeFetcher(
        ssrf_guard=_public_guard(),
        per_domain_min_interval_s=0.04,
        per_domain_jitter_s=0.0,
        url_cache_max_entries=0,
        transport=httpx.MockTransport(handler),
    ) as fetcher:
        docs = await asyncio.gather(
            fetcher.fetch("https://specs.example/p1"),
            fetcher.fetch("https://specs.example/p2"),
            fetcher.fetch("https://specs.example/p3"),
        )
        assert "65W Max" in docs[0].extracted_text
        assert "|" in docs[0].extracted_text  # Markdown table preserved
        # Atomic slot reservation spaces concurrent requests onto distinct time slots
        assert len(timestamps) == 3
        gaps = [timestamps[i + 1] - timestamps[i] for i in range(2)]
        assert all(g >= 0.025 for g in gaps)
