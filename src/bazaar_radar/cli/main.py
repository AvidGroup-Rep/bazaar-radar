"""Multilingual Typer + Rich CLI for Bazaar Radar."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Annotated

import typer
import uvicorn
from pydantic import ValidationError
from rich.console import Console
from rich.table import Table

from bazaar_radar.config import get_settings
from bazaar_radar.connectors.open_facts import OpenFactsClient
from bazaar_radar.errors import BazaarRadarError, make_problem
from bazaar_radar.evidence.fetcher import SafeFetcher
from bazaar_radar.evidence.prov_receipt import verify_decision_receipt
from bazaar_radar.linter.destination_check import check_destination_truth
from bazaar_radar.linter.models import FeedItemInput, LintIssue, LintReport
from bazaar_radar.linter.rules import lint_feed
from bazaar_radar.memory.sleep_consolidator import SleepTimeConsolidator
from bazaar_radar.memory.sqlite_store import SqliteCompactMemoryStore
from bazaar_radar.models import SignedDecisionReceipt
from bazaar_radar.normalizer.engine import normalize_query
from bazaar_radar.normalizer.locale_loader import load_locale
from bazaar_radar.ports.source_port import ISourceProvider
from bazaar_radar.research.orchestrator import ResearchOrchestrator
from bazaar_radar.research.providers.metasearch_provider import MetaSearchSourceProvider
from bazaar_radar.research.providers.rss_provider import RssSourceProvider
from bazaar_radar.research.providers.web_provider import WebSourceProvider

app = typer.Typer(
    name="bazaar-radar",
    help="Multilingual agentic commerce intelligence, anti-slop & merchant feed linter.",
    no_args_is_help=True,
)
console = Console()


def _handle_error(exc: BazaarRadarError) -> None:
    console.print_json(exc.problem.model_dump_json())
    raise typer.Exit(code=1)


@app.command()
def lint(
    feed_path: Annotated[Path, typer.Argument(help="Path to merchant feed JSON file.")],
    lang: Annotated[str, typer.Option("--lang", "-l", help="Locale code (en|fa).")] = "en",
    max_age_hours: Annotated[
        int, typer.Option("--max-age-hours", help="Max price freshness TTL in hours.")
    ] = 24,
    as_json: Annotated[bool, typer.Option("--json", help="Emit raw JSON report.")] = False,
    fail_on_error: Annotated[
        bool, typer.Option("--fail-on-error", help="Exit with code 2 when lint errors exist.")
    ] = False,
    check_destination: Annotated[
        bool,
        typer.Option(
            "--check-destination",
            help="Fetch live destination URLs via SafeFetcher and check JSON-LD price/stock drift.",
        ),
    ] = False,
    check_policies: Annotated[
        bool,
        typer.Option(
            "--check-policies",
            help="With --check-destination, also audit return/shipping schema & GTIN/brand parity.",
        ),
    ] = False,
    check_open_facts: Annotated[
        bool,
        typer.Option(
            "--check-open-facts",
            help="Cross-check item GTINs against Open Beauty/Food/Products Facts (0 API keys).",
        ),
    ] = False,
    spec: Annotated[
        str,
        typer.Option(
            "--spec",
            help="Feed spec profile to validate: ucp (default), acp (OpenAI/Stripe), or both.",
        ),
    ] = "ucp",
) -> None:
    """Lint a merchant feed for 10x/100x currency errors, specs, ACP rules, and stale prices."""
    try:
        if spec not in {"ucp", "acp", "both"}:
            raise BazaarRadarError(
                make_problem(
                    error_code="invalid_lint_spec",
                    title="Unsupported lint specification",
                    status=400,
                    detail=f"Spec '{spec}' is invalid.",
                    next_step="Use --spec ucp, --spec acp, or --spec both.",
                )
            )
        pack = load_locale(lang)
        raw = json.loads(feed_path.read_text(encoding="utf-8"))
        raw_items = raw["items"] if isinstance(raw, dict) and "items" in raw else raw
        items = [FeedItemInput.model_validate(item, strict=False) for item in raw_items]
        report = lint_feed(
            items,
            locale=lang,
            max_price_age_hours=max_age_hours,
            spec=spec,  # type: ignore[arg-type]
        )
        if check_destination or check_open_facts:
            target_items = [
                item
                for item in items
                if (check_destination and item.url)
                or (check_open_facts and item.attributes.get("gtin"))
            ]
            if target_items:
                async def _run_dest() -> list[LintIssue]:
                    of_client = OpenFactsClient() if check_open_facts else None
                    async with SafeFetcher() as fetcher:
                        batches = await asyncio.gather(
                            *(
                                check_destination_truth(
                                    i if check_destination else i.model_copy(update={"url": None}),
                                    fetcher=fetcher,
                                    locale=lang,
                                    check_policies=check_policies,
                                    open_facts_client=of_client,
                                )
                                for i in target_items
                            )
                        )
                        return [issue for batch in batches for issue in batch]

                extra = asyncio.run(_run_dest())
                merged = [*report.issues, *extra]
                err_c = sum(1 for i in merged if i.severity == "error")
                warn_c = sum(1 for i in merged if i.severity == "warning")
                report = LintReport(
                    locale=report.locale,
                    total_items=report.total_items,
                    error_count=err_c,
                    warning_count=warn_c,
                    passed=err_c == 0,
                    issues=merged,
                )
    except BazaarRadarError as exc:
        _handle_error(exc)
        return
    except (OSError, json.JSONDecodeError, ValidationError) as exc:
        _handle_error(
            BazaarRadarError(
                make_problem(
                    error_code="invalid_feed_input",
                    title="Failed to read or validate merchant feed",
                    status=400,
                    detail=str(exc),
                    next_step="Verify the feed file path exists and contains valid JSON items.",
                )
            )
        )
        return

    if as_json:
        console.print_json(report.model_dump_json())
    else:
        table = Table(title=pack.messages["cli_lint_title"])
        table.add_column("Item ID", style="cyan")
        table.add_column("Severity")
        table.add_column("Code", style="bold")
        table.add_column("Message")
        for issue in report.issues:
            sev_style = "red" if issue.severity == "error" else "yellow"
            table.add_row(
                issue.item_id,
                f"[{sev_style}]{issue.severity}[/{sev_style}]",
                issue.code,
                issue.message,
            )
        console.print(table)
        status_msg = (
            pack.messages["cli_lint_passed"]
            if report.passed
            else pack.messages["cli_lint_failed"]
        )
        console.print(
            f"{status_msg} (items={report.total_items}, "
            f"errors={report.error_count}, warnings={report.warning_count})"
        )

    if fail_on_error and not report.passed:
        raise typer.Exit(code=2)


@app.command()
def normalize(
    query: Annotated[str, typer.Argument(help="Product query or price text to normalize.")],
    lang: Annotated[str, typer.Option("--lang", "-l", help="Locale code (en|fa).")] = "en",
) -> None:
    """Normalize multilingual query text, expand synonyms, and parse deterministic money."""
    try:
        result = normalize_query(query, locale=lang)
    except BazaarRadarError as exc:
        _handle_error(exc)
        return
    console.print_json(result.model_dump_json())


@app.command()
def research(
    query: Annotated[str, typer.Argument(help="Product or topic query to research.")],
    feed_url: Annotated[
        list[str] | None, typer.Option("--rss", help="Public RSS/Atom feed URL(s).")
    ] = None,
    web_url: Annotated[
        list[str] | None, typer.Option("--url", help="Public web page URL(s) to fetch & prune.")
    ] = None,
    web_search: Annotated[
        bool,
        typer.Option(
            "--web-search",
            help="Enable zero-API web search via SearXNG (and optional ddgs fallback).",
        ),
    ] = False,
    searxng_url: Annotated[
        str | None,
        typer.Option("--searxng-url", help="Override local SearXNG base URL (e.g. http://127.0.0.1:8888)."),
    ] = None,
    lang: Annotated[str, typer.Option("--lang", "-l", help="Locale code (en|fa).")] = "en",
    window_days: Annotated[int, typer.Option("--days", help="Recency window in days.")] = 30,
) -> None:
    """Run 30-day multi-source market research with anti-slop scoring and alert preservation."""
    settings = get_settings()
    providers: list[ISourceProvider] = []
    if feed_url:
        providers.append(RssSourceProvider(feed_urls=feed_url))
    if web_url:
        providers.append(WebSourceProvider(urls=web_url))
    if web_search or searxng_url or settings.searxng_url:
        providers.append(
            MetaSearchSourceProvider(
                searxng_url=searxng_url,
                enable_ddgs_fallback=True if web_search else None,
            )
        )
    orch = ResearchOrchestrator(providers)
    try:
        summary = asyncio.run(orch.research(query, locale=lang, window_days=window_days))
    except BazaarRadarError as exc:
        _handle_error(exc)
        return
    console.print_json(summary.model_dump_json())


@app.command()
def verify(
    receipt_path: Annotated[Path, typer.Argument(help="Path to SignedDecisionReceipt JSON.")],
    public_key_b64: Annotated[str, typer.Option("--public-key", help="Base64 Ed25519 public key.")],
) -> None:
    """Verify the Ed25519 cryptographic signature of a W3C PROV-O decision receipt."""
    try:
        data = json.loads(receipt_path.read_text(encoding="utf-8"))
        receipt = SignedDecisionReceipt.model_validate(data, strict=False)
        valid = verify_decision_receipt(receipt, public_key_b64)
    except (OSError, json.JSONDecodeError, ValidationError, ValueError) as exc:
        _handle_error(
            BazaarRadarError(
                make_problem(
                    error_code="invalid_receipt_input",
                    title="Failed to read or validate decision receipt",
                    status=400,
                    detail=str(exc),
                    next_step="Verify the receipt JSON file path and Base64 Ed25519 public key.",
                )
            )
        )
        return
    console.print_json(json.dumps({"receipt_id": receipt.receipt_id, "valid": valid}))
    if not valid:
        raise typer.Exit(code=1)


@app.command()
def consolidate(
    db_path: Annotated[
        Path | None, typer.Option("--db", help="Path to SQLite compact memory database.")
    ] = None,
) -> None:
    """Run offline Sleep-Time Consolidator (48h TTL purge & quorum synonym promotion)."""
    settings = get_settings()
    target = db_path or settings.db_path

    async def _run() -> dict[str, object]:
        store = SqliteCompactMemoryStore(target)
        await store.initialize()
        try:
            consolidator = SleepTimeConsolidator(store, slop_max_rows=settings.slop_max_rows)
            report = await consolidator.run_once()
            stats = await store.get_storage_stats()
            return {
                "db_path": str(target),
                "report": report.model_dump(mode="json"),
                "stats": stats,
            }
        finally:
            await store.close()

    console.print_json(json.dumps(asyncio.run(_run())))


@app.command()
def serve(
    host: Annotated[str, typer.Option("--host", help="Bind host.")] = "127.0.0.1",
    port: Annotated[int, typer.Option("--port", help="Bind port.")] = 8088,
) -> None:
    """Serve the FastAPI web linter UI, REST API, and UCP-over-MCP HTTP server."""
    uvicorn.run("bazaar_radar.web_api.app:create_app", factory=True, host=host, port=port)


@app.command()
def mcp(
    transport: Annotated[
        str, typer.Option("--transport", help="MCP transport: stdio or streamable-http.")
    ] = "stdio",
) -> None:
    """Start the MIOU-Safe Bazaar Radar MCP server."""
    from bazaar_radar.mcp_server.server import create_mcp_server

    server = create_mcp_server()
    if transport == "streamable-http":
        server.run(transport="streamable-http")
    else:
        server.run(transport="stdio")


@app.command(name="seo-audit")
def seo_audit(
    robots_path: Annotated[
        Path | None, typer.Option("--robots", help="Path to local robots.txt file.")
    ] = None,
    html_path: Annotated[
        Path | None, typer.Option("--html", help="Path to local product/category HTML file.")
    ] = None,
    llms_path: Annotated[
        Path | None, typer.Option("--llms-txt", help="Path to local llms.txt file.")
    ] = None,
    url: Annotated[
        list[str] | None, typer.Option("--url", help="Storefront URL(s) to check for facet bloat.")
    ] = None,
) -> None:
    """Run deterministic e-commerce SEO & GEO readiness checks on local files and URLs."""
    from bazaar_radar.seo import (
        audit_faceted_urls,
        audit_robots_txt,
        score_page_geo_readiness,
        validate_llms_txt,
    )

    output: dict[str, object] = {}
    if robots_path is not None:
        output["crawler_governance"] = audit_robots_txt(
            robots_path.read_text(encoding="utf-8")
        ).model_dump()
    if url:
        output["facet_audit"] = audit_faceted_urls(url).model_dump()
    if html_path is not None:
        output["geo_readiness"] = score_page_geo_readiness(
            html_path.read_text(encoding="utf-8")
        ).model_dump()
    if llms_path is not None:
        output["llms_txt_validation"] = validate_llms_txt(
            llms_path.read_text(encoding="utf-8")
        ).model_dump()
    console.print_json(json.dumps(output, ensure_ascii=False))
