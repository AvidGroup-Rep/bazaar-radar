"""Offline unit tests for 30-day ResearchOrchestrator, RSS/Web providers, and AlertLane."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from email.utils import format_datetime

import httpx

from bazaar_radar.evidence.fetcher import SafeFetcher
from bazaar_radar.evidence.ssrf_guard import SSRFGuard
from bazaar_radar.research.orchestrator import ResearchOrchestrator
from bazaar_radar.research.providers.rss_provider import RssSourceProvider
from bazaar_radar.research.providers.web_provider import WebSourceProvider


async def test_research_orchestrator_rss_web_and_alert_lane() -> None:
    now = datetime.now(UTC)
    recent_date = format_datetime(now - timedelta(days=3))
    stale_date = format_datetime(now - timedelta(days=60))

    rss_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
    <rss version="2.0"><channel><title>Tech Feed</title>
      <item>
        <title>GaN 65W charger overheating defect reported</title>
        <link>https://news.example/gan-defect</link>
        <description>Buyers returned units due to overheating and defective prongs.</description>
        <pubDate>{recent_date}</pubDate>
      </item>
      <item>
        <title>Old GaN 65W charger review</title>
        <link>https://news.example/old</link>
        <description>This old charger article should be excluded by 30-day cutoff.</description>
        <pubDate>{stale_date}</pubDate>
      </item>
    </channel></rss>"""

    web_html = (
        "<html><body><article><p>In today's fast-paced world this GaN 65W charger is a "
        "game changer with revolutionary design and unmatched quality.</p></article></body></html>"
    )

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        if request.url.path == "/feed.xml":
            return httpx.Response(200, text=rss_xml, headers={"content-type": "application/xml"})
        return httpx.Response(200, text=web_html, headers={"content-type": "text/html"})

    guard = SSRFGuard(resolver=lambda host, port: ["93.184.216.34"])
    fetcher = SafeFetcher(
        ssrf_guard=guard,
        per_domain_min_interval_s=0.0,
        transport=httpx.MockTransport(handler),
    )

    rss_provider = RssSourceProvider(feed_urls=["https://news.example/feed.xml"], fetcher=fetcher)
    web_provider = WebSourceProvider(urls=["https://blog.example/gan-review"], fetcher=fetcher)

    orch = ResearchOrchestrator([rss_provider, web_provider])
    summary = await orch.research("GaN 65W charger", locale="en", window_days=30, now=now)

    assert summary.provider_errors == {}
    assert summary.total_fetched == 2  # stale RSS item excluded
    assert summary.slop_count == 1  # web promo page flagged as slop
    assert len(summary.alerts) == 1  # low-engagement overheating/defective alert preserved
    assert "overheating" in summary.alerts[0].matched_signals
