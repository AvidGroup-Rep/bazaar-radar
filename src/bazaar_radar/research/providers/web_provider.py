"""Safe web page source provider implementing ISourceProvider with BM25 pruning."""

from __future__ import annotations

import asyncio
from typing import Any
from urllib.parse import urlparse

from bazaar_radar.errors import BazaarRadarError
from bazaar_radar.evidence.fetcher import SafeFetcher
from bazaar_radar.linter.destination_check import (
    extract_structured_page_data,
    format_structured_header,
)
from bazaar_radar.normalizer.engine import normalize_text
from bazaar_radar.research.bm25_prune import bm25_prune_markdown


class WebSourceProvider:
    """Fetches public web pages concurrently via SafeFetcher and prunes noise via BM25."""

    def __init__(
        self,
        *,
        urls: list[str],
        fetcher: SafeFetcher | None = None,
        max_page_chars: int = 4500,
        provider_id: str = "web",
        supported_locales: frozenset[str] = frozenset({"en", "fa"}),
    ) -> None:
        self._urls = urls
        self._fetcher = fetcher or SafeFetcher()
        self._max_page_chars = max(500, max_page_chars)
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
        if locale not in self._supported_locales:
            return []
        _ = window_days  # Web pages are timestamped by fetched_at
        query_tokens = [tok for tok in normalize_text(query).split() if len(tok) >= 2]

        async def _fetch_one(idx: int, url: str) -> dict[str, Any] | None:
            try:
                doc = await self._fetcher.fetch(url)
            except BazaarRadarError:
                return None
            if doc.status_code >= 400:
                return None
            text = doc.extracted_text or doc.raw_html
            norm = normalize_text(text)
            if query_tokens and not any(tok in norm for tok in query_tokens):
                return None
            header = format_structured_header(extract_structured_page_data(doc.raw_html))
            combined = f"{header}\n\n{text}".strip() if header else text
            pruned = bm25_prune_markdown(combined, query, max_chars=self._max_page_chars)
            domain = urlparse(doc.final_url).netloc
            return {
                "doc_id": f"{self._provider_id}:{idx}:{doc.final_url}",
                "title": domain,
                "text": pruned,
                "source_uri": doc.final_url,
                "published_at": doc.fetched_at.isoformat(),
                "engagement_count": 0,
                "provider_id": self._provider_id,
            }

        fetched = await asyncio.gather(
            *(_fetch_one(idx, url) for idx, url in enumerate(self._urls[:limit]))
        )
        return [row for row in fetched if row is not None]
