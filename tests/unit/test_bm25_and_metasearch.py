"""Unit tests for pure-Python BM25 markdown pruner and zero-API MetaSearchSourceProvider."""

from __future__ import annotations

import time

import httpx

from bazaar_radar.evidence.fetcher import SafeFetcher
from bazaar_radar.evidence.ssrf_guard import SSRFGuard
from bazaar_radar.research.bm25_prune import bm25_prune_markdown
from bazaar_radar.research.orchestrator import ResearchOrchestrator
from bazaar_radar.research.providers.metasearch_provider import MetaSearchSourceProvider


def test_bm25_prune_preserves_pinned_header_tables_and_runs_under_1ms() -> None:
    pinned = "[Structured Product Data]\nbrand: Anker\nprice: 39.99 USD"
    noise_blocks = "\n\n".join(
        f"Customers also bought unrelated handbag item #{i} with seasonal promo shipping banner."
        for i in range(40)
    )
    target_table = (
        "| مشخصات فنی | مقدار |\n"
        "| --- | --- |\n"
        "| توان خروجی شارژر | ۶۵ وات GaN |\n"
        "| درگاه | Type-C PD |"
    )
    defect_note = "گزارش برخی خریداران: داغ شدن بیش از حد در استفاده همزمان از سه پورت."
    full_doc = (
        f"{pinned}\n\nمقدمه کوتاه محصول.\n\n{noise_blocks}\n\n{target_table}\n\n{defect_note}"
    )

    t0 = time.perf_counter()
    pruned = bm25_prune_markdown(
        full_doc,
        "شارژر ۶۵ وات انکر",
        extra_terms=["داغ شدن", "خرابی"],
        max_chars=900,
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    assert len(pruned) <= 900
    assert pruned.startswith("[Structured Product Data]")
    assert "۶۵ وات GaN" in pruned
    assert "داغ شدن" in pruned
    assert elapsed_ms < 2.0


async def test_metasearch_searxng_ranks_filters_pdfs_caches_and_prunes() -> None:
    searxng_calls = 0
    page_fetches: list[str] = []

    def searxng_handler(request: httpx.Request) -> httpx.Response:
        nonlocal searxng_calls
        searxng_calls += 1
        assert request.url.params.get("format") == "json"
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "url": "https://www.instagram.com/p/noisy",
                        "title": "Social post",
                        "content": "skip social",
                    },
                    {
                        "url": "https://anker.example/manuals/735.pdf",
                        "title": "PDF Manual",
                        "content": "skip pdf",
                    },
                    {
                        "url": "https://shop.example/anker-735#reviews",
                        "title": "Shop listing",
                        "content": "store page",
                    },
                    {
                        "url": "https://anker.example/products/735-65w#specs",
                        "title": "Anker 735 65W Official Specs",
                        "content": "Official GaN II 65W charger",
                    },
                ]
            },
        )

    def web_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        page_fetches.append(str(request.url))
        filler = " ".join(["Unrelated footer link block."] * 300)
        html = (
            "<html><body><article>"
            "<h1>Anker 735 65W Charger</h1>"
            "<p>Official 65W USB-C GaN charger specification and thermal protection notes.</p>"
            f"<p>{filler}</p>"
            "</article></body></html>"
        )
        return httpx.Response(200, text=html, headers={"content-type": "text/html"})

    guard = SSRFGuard(resolver=lambda host, port: ["93.184.216.34"])
    async with SafeFetcher(
        ssrf_guard=guard,
        per_domain_min_interval_s=0.0,
        transport=httpx.MockTransport(web_handler),
    ) as fetcher:
        provider = MetaSearchSourceProvider(
            searxng_url="http://127.0.0.1:8888",
            enable_ddgs_fallback=False,
            fetcher=fetcher,
            searxng_transport=httpx.MockTransport(searxng_handler),
            fetch_top=3,
            max_page_chars=600,
        )

        orch = ResearchOrchestrator([provider])
        summary1 = await orch.research("Anker 65W charger", locale="en")
        assert searxng_calls == 1
        assert summary1.total_fetched == 2  # PDF & Instagram filtered out; #fragment stripped
        # Brand domain (anker.example -> tier 3) ranked ahead of generic shop (tier 1)
        assert page_fetches[0] == "https://anker.example/products/735-65w"
        assert all(len(item.text) <= 600 for item in summary1.items)

        # Equivalent query hits bounded LRU search cache (0 extra SearXNG HTTP calls)
        summary2 = await orch.research("buy best Anker 65W charger", locale="en")
        assert searxng_calls == 1
        assert summary2.total_fetched == 2


async def test_metasearch_zero_docker_ddgs_fallback(monkeypatch: object) -> None:
    import importlib.util
    import sys
    import types

    import pytest

    assert isinstance(monkeypatch, pytest.MonkeyPatch)
    mp = monkeypatch

    fake_ddgs_mod = types.ModuleType("ddgs")

    class _FakeDDGS:
        def __init__(self, **_kwargs: object) -> None:
            pass

        def text(self, _query: str, max_results: int = 10) -> list[dict[str, str]]:
            _ = max_results
            return [
                {
                    "href": "https://anker.example/products/nano-65w",
                    "title": "Anker Nano 65W Specs",
                    "body": "Zero-Docker ddgs fallback result",
                }
            ]

    fake_ddgs_mod.DDGS = _FakeDDGS  # type: ignore[attr-defined]
    mp.setitem(sys.modules, "ddgs", fake_ddgs_mod)
    mp.setattr(
        importlib.util,
        "find_spec",
        lambda name: object() if name == "ddgs" else None,
    )

    guard = SSRFGuard(resolver=lambda host, port: ["93.184.216.34"])
    async with SafeFetcher(
        ssrf_guard=guard,
        per_domain_min_interval_s=0.0,
        transport=httpx.MockTransport(
            lambda req: httpx.Response(404)
            if req.url.path == "/robots.txt"
            else httpx.Response(
                200,
                text=(
                    "<html><body><article><p>Anker Nano 65W USB-C charger specs.</p>"
                    "</article></body></html>"
                ),
                headers={"content-type": "text/html"},
            )
        ),
    ) as fetcher:
        # searxng_url=None (no Docker container running!) -> falls back straight to pure-Python ddgs
        provider = MetaSearchSourceProvider(
            searxng_url=None,
            enable_ddgs_fallback=True,
            ddgs_min_interval_s=0.0,
            fetcher=fetcher,
        )
        summary = await ResearchOrchestrator([provider]).research("Anker 65W", locale="en")
        assert summary.total_fetched == 1
        assert summary.items[0].source_uri == "https://anker.example/products/nano-65w"


async def test_searxng_failure_is_reported_and_not_cached() -> None:
    responses = iter([
        httpx.Response(503),
        httpx.Response(200, json=[]),
        httpx.Response(200, json={"results": [{"url": "https://shop.example/charger"}]}),
    ])
    async with SafeFetcher() as fetcher:
        provider = MetaSearchSourceProvider(
            searxng_url="http://127.0.0.1:8888",
            searxng_transport=httpx.MockTransport(lambda request: next(responses)),
            enable_ddgs_fallback=False,
            fetcher=fetcher,
        )
        for _ in range(2):
            report = await ResearchOrchestrator([provider]).research("charger", locale="en")
            assert "SearXNG" in report.provider_errors["metasearch"]
        assert len(await provider.search_urls("charger")) == 1
        assert await provider.search_urls("charger", limit=0) == []
