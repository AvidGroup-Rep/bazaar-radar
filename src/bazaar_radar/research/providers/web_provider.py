"""Safe web page source provider implementing ISourceProvider."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

from bazaar_radar.evidence.fetcher import SafeFetcher
from bazaar_radar.normalizer.engine import normalize_text


class WebSourceProvider:
    """Fetches public web pages via SafeFetcher and extracts clean text."""

    def __init__(
        self,
        *,
        urls: list[str],
        fetcher: SafeFetcher | None = None,
        provider_id: str = "web",
        supported_locales: frozenset[str] = frozenset({"en", "fa"}),
    ) -> None:
        self._urls = urls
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
        if locale not in self._supported_locales:
            return []
        _ = window_days  # Web pages are timestamped by fetched_at
        query_tokens = [tok for tok in normalize_text(query).split() if len(tok) >= 2]
        results: list[dict[str, Any]] = []

        for idx, url in enumerate(self._urls[:limit]):
            doc = await self._fetcher.fetch(url)
            text = doc.extracted_text or doc.raw_html
            norm = normalize_text(text)
            if query_tokens and not any(tok in norm for tok in query_tokens):
                continue
            domain = urlparse(doc.final_url).netloc
            results.append(
                {
                    "doc_id": f"{self._provider_id}:{idx}:{doc.final_url}",
                    "title": domain,
                    "text": text,
                    "source_uri": doc.final_url,
                    "published_at": doc.fetched_at.isoformat(),
                    "engagement_count": 0,
                    "provider_id": self._provider_id,
                }
            )
        return results
