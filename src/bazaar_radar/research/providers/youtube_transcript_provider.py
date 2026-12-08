"""Public YouTube timedtext/transcript source provider implementing ISourceProvider."""

from __future__ import annotations

import html
from datetime import UTC, datetime
from typing import Any

from lxml import etree

from bazaar_radar.evidence.fetcher import SafeFetcher
from bazaar_radar.normalizer.engine import normalize_text


def parse_timedtext_xml(xml_body: str) -> str:
    """Extract clean concatenated transcript text from YouTube timedtext XML."""
    parser = etree.XMLParser(resolve_entities=False, no_network=True, recover=True)
    root = etree.fromstring(xml_body.encode("utf-8"), parser=parser)
    if root is None:
        return ""
    segments: list[str] = []
    for node in root.findall(".//text"):
        raw = "".join(node.itertext()).strip()
        if raw:
            segments.append(html.unescape(raw).replace("\n", " "))
    return " ".join(segments).strip()


class YouTubeTranscriptProvider:
    """Fetches public YouTube caption/timedtext XML via SafeFetcher (MIOU-Safe, no cookies)."""

    def __init__(
        self,
        *,
        video_ids: list[str],
        fetcher: SafeFetcher | None = None,
        provider_id: str = "youtube_transcript",
        supported_locales: frozenset[str] = frozenset({"en", "fa"}),
    ) -> None:
        self._video_ids = video_ids
        self._fetcher = fetcher or SafeFetcher()
        self._provider_id = provider_id
        self._supported_locales = supported_locales

    @property
    def provider_id(self) -> str:
        return self._provider_id

    @property
    def supported_locales(self) -> frozenset[str]:
        return self._supported_locales

    async def fetch_recent(
        self,
        query: str,
        locale: str,
        window_days: int = 30,
        limit: int = 15,
    ) -> list[dict[str, Any]]:
        """Fetch public timedtext captions for configured video IDs matching query tokens."""
        if locale not in self._supported_locales:
            return []
        _ = window_days
        query_tokens = [tok for tok in normalize_text(query).split() if len(tok) >= 2]
        results: list[dict[str, Any]] = []

        for video_id in self._video_ids[:limit]:
            caption_url = f"https://video.google.com/timedtext?lang={locale}&v={video_id}"
            doc = await self._fetcher.fetch(caption_url)
            if doc.status_code != 200 or not doc.raw_html.strip():
                continue
            transcript = parse_timedtext_xml(doc.raw_html)
            if not transcript:
                continue
            norm = normalize_text(transcript)
            if query_tokens and not any(tok in norm for tok in query_tokens):
                continue

            results.append(
                {
                    "doc_id": f"{self._provider_id}:{video_id}",
                    "title": f"YouTube transcript {video_id}",
                    "text": transcript,
                    "source_uri": f"https://www.youtube.com/watch?v={video_id}",
                    "published_at": datetime.now(UTC).isoformat(),
                    "engagement_count": 0,
                    "provider_id": self._provider_id,
                }
            )
        return results
