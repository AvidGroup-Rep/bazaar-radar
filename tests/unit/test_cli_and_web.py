"""Unit tests for Typer CLI commands, FastAPI web linter UI/API, plugins & JS fallback."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from bazaar_radar.cli import main as cli_module
from bazaar_radar.cli.main import app as cli_app
from bazaar_radar.evidence.fetcher import SafeFetcher
from bazaar_radar.evidence.ssrf_guard import SSRFGuard
from bazaar_radar.linter.models import FeedItemInput, LintIssue
from bazaar_radar.mcp_server import server as mcp_server_module
from bazaar_radar.models import NormalizedMoney
from bazaar_radar.plugins import PluginRegistry
from bazaar_radar.web_api.app import create_app

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"
runner = CliRunner()


def test_cli_lint_and_normalize_en_and_fa() -> None:
    fa_feed = FIXTURES_DIR / "sample_feed_fa.json"
    res = runner.invoke(cli_app, ["lint", str(fa_feed), "--lang", "fa", "--json"])
    assert res.exit_code == 0
    payload = json.loads(res.stdout)
    assert payload["locale"] == "fa"
    assert payload["error_count"] >= 2

    norm_res = runner.invoke(cli_app, ["normalize", "Fast charge Type-C $39.99", "--lang", "en"])
    assert norm_res.exit_code == 0
    norm_data = json.loads(norm_res.stdout)
    assert "fast_charging" in norm_data["canonical_terms"]
    assert norm_data["extracted_money"]["amount_minor"] == 3999


def test_web_api_lint_and_bidi_ui() -> None:
    with TestClient(create_app()) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        ui = client.get("/linter")
        assert ui.status_code == 200
        assert "Bazaar Radar" in ui.text
        assert 'dir="ltr"' in ui.text

        raw = json.loads((FIXTURES_DIR / "sample_feed_en.json").read_text(encoding="utf-8"))
        resp = client.post("/api/v1/lint", json={"locale": "en", "items": raw["items"]})
        assert resp.status_code == 200
        body = resp.json()
        assert body["passed"] is False
        assert body["error_count"] >= 2

        bad = client.post("/api/v1/lint", json={"locale": "xx", "items": raw["items"]})
        assert bad.status_code == 400
        assert bad.headers["content-type"].startswith("application/problem+json")
        assert "next_step" in bad.json()


def test_web_api_and_cli_check_destination_jit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    html = """
    <html><head>
      <script type="application/ld+json">
      {"@type": "Offer", "price": "59.99", "availability": "https://schema.org/OutOfStock"}
      </script>
    </head><body><div id="app"></div></body></html>
    """

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(200, text=html, headers={"content-type": "text/html"})

    guard = SSRFGuard(resolver=lambda host, port: ["93.184.216.34"])
    mock_fetcher = SafeFetcher(
        ssrf_guard=guard,
        per_domain_min_interval_s=0.0,
        transport=httpx.MockTransport(handler),
    )

    item_payload = [
        {
            "item_id": "jit-api-1",
            "title": "Anker 65W Charger",
            "category": "charger",
            "price": 39.00,
            "in_stock": True,
            "url": "https://shop.example/anker-65w",
            "attributes": {"wattage_w": 65, "port_type": "usb_c"},
        }
    ]

    with TestClient(create_app(fetcher=mock_fetcher)) as client:
        resp = client.post(
            "/api/v1/lint",
            json={"locale": "en", "check_destination": True, "items": item_payload},
        )
        assert resp.status_code == 200
        codes = {i["code"] for i in resp.json()["issues"]}
        assert "DESTINATION_PRICE_DRIFT" in codes
        assert "OUT_OF_STOCK_MISMATCH" in codes

    feed_file = tmp_path / "jit_feed.json"
    feed_file.write_text(json.dumps({"items": item_payload}), encoding="utf-8")
    monkeypatch.setattr(cli_module, "SafeFetcher", lambda: mock_fetcher)
    cli_res = runner.invoke(
        cli_app, ["lint", str(feed_file), "--lang", "en", "--check-destination", "--json"]
    )
    assert cli_res.exit_code == 0
    cli_codes = {i["code"] for i in json.loads(cli_res.stdout)["issues"]}
    assert "DESTINATION_PRICE_DRIFT" in cli_codes
    assert "OUT_OF_STOCK_MISMATCH" in cli_codes


async def test_safe_fetcher_invokes_crawl4ai_fallback_on_empty_js_shell() -> None:
    js_only_html = "<html><body><div id='root'></div><script>window.boot()</script></body></html>"

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(200, text=js_only_html, headers={"content-type": "text/html"})

    async def fake_crawl4ai(url: str, raw_html: str) -> str:
        _ = raw_html
        return f"Hydrated JS specs from {url}"

    guard = SSRFGuard(resolver=lambda host, port: ["93.184.216.34"])
    fetcher = SafeFetcher(
        ssrf_guard=guard,
        per_domain_min_interval_s=0.0,
        js_fallback=fake_crawl4ai,
        transport=httpx.MockTransport(handler),
    )
    doc = await fetcher.fetch("https://spa.example/item")
    assert doc.extracted_text == "Hydrated JS specs from https://spa.example/item"


async def test_mcp_server_auto_discovers_catalog_plugin(monkeypatch: pytest.MonkeyPatch) -> None:
    class _FakeCatalogPlugin:
        @property
        def marketplace_id(self) -> str:
            return "demo-market"

        async def search_offers(
            self, normalized_query: str, max_price: NormalizedMoney | None, limit: int = 10
        ) -> list[dict[str, Any]]:
            _ = (max_price, limit)
            return [{"seller_key": "s-1", "query": normalized_query}]

        async def get_live_offer(self, seller_key: str, variant_id: str) -> dict[str, Any] | None:
            return {"seller_key": seller_key, "variant_id": variant_id}

        async def create_checkout_link(self, seller_key: str, variant_id: str, qty: int = 1) -> str:
            return f"https://demo.example/checkout/{seller_key}/{variant_id}?qty={qty}"

    monkeypatch.setattr(
        mcp_server_module,
        "discover_plugins",
        lambda: PluginRegistry(loaded={"demo": _FakeCatalogPlugin}),
    )
    server = mcp_server_module.create_mcp_server()
    result = await server.call_tool(
        "bazaar_create_checkout_link",
        {"seller_key": "s-1", "variant_id": "v-9", "qty": 2},
    )
    assert result is not None
    assert "demo.example/checkout/s-1/v-9?qty=2" in str(result)


def test_destination_workers_are_bounded_and_preserve_order(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    workers: set[asyncio.Task[Any] | None] = set()

    async def check(item: FeedItemInput, **kwargs: Any) -> list[LintIssue]:
        workers.add(asyncio.current_task())
        await asyncio.sleep(0.01 if item.item_id == "0" else 0)
        return [LintIssue(item_id=item.item_id, code="TEST", severity="warning", message="test")]

    monkeypatch.setattr("bazaar_radar.web_api.app.check_destination_truth", check)
    items = [
        {
            "item_id": str(i),
            "title": "Charger",
            "category": "charger",
            "price": 39,
            "url": f"https://shop.example/{i}",
        }
        for i in range(50)
    ]
    with TestClient(create_app()) as client:
        response = client.post("/api/v1/lint", json={"items": items, "check_destination": True})
    assert response.status_code == 200
    assert len(workers) == 10
    ids = [issue["item_id"] for issue in response.json()["issues"] if issue["code"] == "TEST"]
    assert ids == [str(i) for i in range(50)]
