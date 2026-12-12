"""Shared research entry point for the CLI and MCP server."""

from bazaar_radar.config import get_settings
from bazaar_radar.evidence.fetcher import SafeFetcher
from bazaar_radar.ports.source_port import ISourceProvider
from bazaar_radar.research.orchestrator import ResearchOrchestrator, ResearchSummary
from bazaar_radar.research.providers import (
    MetaSearchSourceProvider,
    RssSourceProvider,
    WebSourceProvider,
)


async def run_research(
    query: str,
    locale: str,
    window_days: int,
    *,
    rss_urls: list[str] | None,
    web_urls: list[str] | None,
    enable_web_search: bool,
    searxng_url: str | None = None,
    source_providers: list[ISourceProvider] | None = None,
) -> ResearchSummary:
    """Share one connection pool and concurrency budget across built-in sources."""
    providers = list(source_providers or [])
    async with SafeFetcher() as fetcher:
        if rss_urls:
            providers.append(RssSourceProvider(feed_urls=rss_urls, fetcher=fetcher))
        if web_urls:
            providers.append(WebSourceProvider(urls=web_urls, fetcher=fetcher))
        if enable_web_search or searxng_url or get_settings().searxng_url:
            providers.append(
                MetaSearchSourceProvider(
                    fetcher=fetcher,
                    searxng_url=searxng_url,
                    enable_ddgs_fallback=True if enable_web_search else None,
                )
            )
        return await ResearchOrchestrator(providers).research(
            query, locale=locale, window_days=window_days
        )
