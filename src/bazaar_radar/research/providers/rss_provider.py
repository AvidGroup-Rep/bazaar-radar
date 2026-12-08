"""XXE-safe RSS/Atom source provider implementing ISourceProvider."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from typing import Any

from lxml import etree

from bazaar_radar.evidence.fetcher import SafeFetcher
from bazaar_radar.normalizer.engine import normalize_text


def _parse_pub_date(raw: str | None) -> datetime:
    if not raw:
        return datetime.now(UTC)
    try:
        dt = parsedate_to_datetime(raw.strip())
        return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)
    except (TypeError, ValueError):
        try:
            dt = datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
            return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)
        except ValueError:
            return datetime.now(UTC)


class RssSourceProvider:
    """Fetches and filters RSS/Atom feeds via SafeFetcher."""

    def __init__(
        self,
        *,
        feed_urls: list[str],
        fetcher: SafeFetcher | None = None,
        provider_id: str = "rss",
        supported_locales: frozenset[str] = frozenset({"en", "fa"}),
    ) -> None:
        self._feed_urls = feed_urls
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
        """Fetch RSS items matching query tokens within the last `window_days` days."""
        if locale not in self._supported_locales:
            return []
        cutoff = datetime.now(UTC) - timedelta(days=window_days)
        query_tokens = [tok for tok in normalize_text(query).split() if len(tok) >= 2]
        parser = etree.XMLParser(resolve_entities=False, no_network=True, recover=True)

        results: list[dict[str, Any]] = []
        for feed_url in self._feed_urls:
            if len(results) >= limit:
                break
            doc = await self._fetcher.fetch(feed_url)
            root = etree.fromstring(doc.raw_html.encode("utf-8"), parser=parser)
            if root is None:
                continue

            items = root.findall(".//item")
            for idx, item in enumerate(items):
                title = (item.findtext("title") or "").strip()
                link = (item.findtext("link") or feed_url).strip()
                desc = (item.findtext("description") or "").strip()
                pub_dt = _parse_pub_date(item.findtext("pubDate"))
                if pub_dt < cutoff:
                    continue

                haystack = normalize_text(f"{title} {desc}")
                if query_tokens and not any(tok in haystack for tok in query_tokens):
                    continue

                results.append(
                    {
                        "doc_id": f"{self._provider_id}:{idx}:{link}",
                        "title": title,
                        "text": f"{title}. {desc}".strip(),
                        "source_uri": link,
                        "published_at": pub_dt.isoformat(),
                        "engagement_count": 0,
                        "provider_id": self._provider_id,
                    }
                )
                if len(results) >= limit:
                    break
        return results
