"""FastAPI application mounting /api/v1/lint, /linter BiDi UI, /.well-known/ucp, and /mcp."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import BaseModel, ConfigDict, Field

from bazaar_radar import __version__
from bazaar_radar.errors import BazaarRadarError
from bazaar_radar.evidence.fetcher import SafeFetcher
from bazaar_radar.linter.destination_check import check_destination_truth
from bazaar_radar.linter.models import FeedItemInput, LintIssue, LintReport
from bazaar_radar.linter.rules import lint_feed
from bazaar_radar.mcp_server.server import create_mcp_server
from bazaar_radar.mcp_server.ucp_manifest import build_ucp_manifest
from bazaar_radar.plugins import discover_plugins
from bazaar_radar.ports.catalog_port import ICatalogProvider
from bazaar_radar.ports.source_port import ISourceProvider

STATIC_DIR = Path(__file__).resolve().parent / "static"
_MAX_CONCURRENT_DEST_CHECKS = 10


@lru_cache(maxsize=1)
def _load_linter_html() -> str:
    return (STATIC_DIR / "index.html").read_text(encoding="utf-8")


class LintRequest(BaseModel):
    """JSON payload for POST /api/v1/lint."""

    model_config = ConfigDict(strict=False, frozen=True)

    locale: str = Field(default="en", min_length=2, max_length=10)
    max_price_age_hours: int = Field(default=24, ge=1, le=720)
    check_destination: bool = Field(default=False)
    items: list[FeedItemInput]


def create_app(
    *,
    catalog_provider: ICatalogProvider | None = None,
    source_providers: list[ISourceProvider] | None = None,
    fetcher: SafeFetcher | None = None,
) -> FastAPI:
    """Create and configure the Bazaar Radar FastAPI application with live MCP lifespan."""
    if catalog_provider is None or source_providers is None:
        discovered_catalog, discovered_sources = discover_plugins().resolve_providers()
        if catalog_provider is None:
            catalog_provider = discovered_catalog
        if source_providers is None:
            source_providers = discovered_sources

    mcp_server = create_mcp_server(
        catalog_provider=catalog_provider,
        source_providers=source_providers,
    )
    transport_security = TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=[
            "127.0.0.1",
            "127.0.0.1:*",
            "localhost",
            "localhost:*",
            "[::1]",
            "[::1]:*",
            "testserver",
            "testserver:*",
        ],
        allowed_origins=[
            "http://127.0.0.1:*",
            "http://localhost:*",
            "http://[::1]:*",
            "http://testserver",
        ],
    )
    mcp_app = mcp_server.streamable_http_app(
        streamable_http_path="/",
        json_response=True,
        stateless_http=True,
        transport_security=transport_security,
    )

    shared_fetcher = fetcher or SafeFetcher()

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        try:
            async with mcp_server.session_manager.run():
                yield
        finally:
            await shared_fetcher.aclose()

    app = FastAPI(
        title="Bazaar Radar API",
        version=__version__,
        description="Multilingual commerce intelligence, anti-slop & merchant feed linter API.",
        lifespan=lifespan,
    )

    @app.exception_handler(BazaarRadarError)
    async def handle_bazaar_error(request: Request, exc: BazaarRadarError) -> JSONResponse:
        _ = request
        return JSONResponse(
            status_code=exc.problem.status,
            media_type="application/problem+json",
            content=exc.problem.model_dump(mode="json"),
        )

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok", "service": "bazaar-radar"}

    @app.post("/api/v1/lint", response_model=LintReport)
    async def api_lint_feed(payload: LintRequest) -> LintReport:
        report = lint_feed(
            payload.items,
            locale=payload.locale,
            max_price_age_hours=payload.max_price_age_hours,
        )
        if not payload.check_destination:
            return report

        active_fetcher = shared_fetcher
        url_items = [item for item in payload.items if item.url]
        if not url_items:
            return report

        # Workers claim the next item before yielding. Preserve feed order in the report.
        pending = enumerate(url_items)
        dest_results: list[list[LintIssue]] = [[] for _ in url_items]

        async def _worker() -> None:
            for index, item in pending:
                dest_results[index] = await check_destination_truth(
                    item, fetcher=active_fetcher, locale=payload.locale
                )

        async with asyncio.TaskGroup() as group:
            for _ in range(min(len(url_items), _MAX_CONCURRENT_DEST_CHECKS)):
                group.create_task(_worker())
        merged_issues: list[LintIssue] = list(report.issues)
        for batch in dest_results:
            merged_issues.extend(batch)
        err_count = sum(1 for i in merged_issues if i.severity == "error")
        warn_count = sum(1 for i in merged_issues if i.severity == "warning")
        return LintReport(
            locale=report.locale,
            total_items=report.total_items,
            error_count=err_count,
            warning_count=warn_count,
            passed=err_count == 0,
            issues=merged_issues,
        )

    @app.get("/linter", response_class=HTMLResponse)
    async def linter_ui() -> HTMLResponse:
        return HTMLResponse(content=_load_linter_html())

    @app.get("/.well-known/ucp")
    async def ucp_manifest(request: Request) -> dict[str, Any]:
        return build_ucp_manifest(base_url=str(request.base_url))

    @app.get("/")
    async def root() -> dict[str, Any]:
        return {
            "service": "bazaar-radar",
            "endpoints": {
                "health": "/health",
                "ucp_manifest": "/.well-known/ucp",
                "mcp": "/mcp/",
                "linter_ui": "/linter",
                "lint_api": "/api/v1/lint",
            },
        }

    app.mount("/mcp", mcp_app)
    return app
