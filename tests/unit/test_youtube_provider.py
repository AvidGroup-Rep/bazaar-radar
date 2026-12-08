"""Offline unit tests for YouTubeTranscriptProvider (ISourceProvider)."""

from __future__ import annotations

import httpx

from bazaar_radar.evidence.fetcher import SafeFetcher
from bazaar_radar.evidence.ssrf_guard import SSRFGuard
from bazaar_radar.ports.source_port import ISourceProvider
from bazaar_radar.research.providers.youtube_transcript_provider import (
    YouTubeTranscriptProvider,
    parse_timedtext_xml,
)


def test_parse_timedtext_xml_unescapes_entities() -> None:
    xml = (
        '<?xml version="1.0" encoding="utf-8"?>'
        "<transcript>"
        '<text start="0.0" dur="3.5">Tested the Anker 65W GaN &amp; USB-C PD output.</text>'
        '<text start="3.5" dur="4.0">However, it runs warm under sustained load.</text>'
        "</transcript>"
    )
    text = parse_timedtext_xml(xml)
    assert "Anker 65W GaN & USB-C PD" in text
    assert "However, it runs warm" in text


async def test_youtube_transcript_provider_offline_fetch() -> None:
    xml = (
        '<?xml version="1.0" encoding="utf-8"?>'
        "<transcript>"
        '<text start="0.0" dur="5.0">65W GaN charger review with overheating caveat.</text>'
        "</transcript>"
    )

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(200, text=xml, headers={"content-type": "application/xml"})

    guard = SSRFGuard(resolver=lambda host, port: ["142.250.185.14"])
    fetcher = SafeFetcher(
        ssrf_guard=guard,
        per_domain_min_interval_s=0.0,
        transport=httpx.MockTransport(handler),
    )
    provider = YouTubeTranscriptProvider(video_ids=["dQw4w9WgXcQ"], fetcher=fetcher)
    assert isinstance(provider, ISourceProvider)

    items = await provider.fetch_recent("GaN charger", locale="en")
    assert len(items) == 1
    assert items[0]["provider_id"] == "youtube_transcript"
    assert "overheating" in items[0]["text"]
    assert items[0]["source_uri"] == "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
