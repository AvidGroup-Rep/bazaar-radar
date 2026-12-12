"""Zero-API meta-search source provider (SearXNG JSON + opt-in ddgs) with BM25 pruning."""

from __future__ import annotations

import asyncio
import hashlib
import importlib.util
import re
import secrets
import time
from collections import OrderedDict
from pathlib import Path
from typing import Any
from urllib.parse import urldefrag, urlparse

import httpx

from bazaar_radar.config import get_settings
from bazaar_radar.errors import BazaarRadarError
from bazaar_radar.evidence.fetcher import SafeFetcher
from bazaar_radar.linter.destination_check import (
    extract_structured_page_data,
    format_structured_header,
)
from bazaar_radar.normalizer.engine import build_canonical_cache_key, normalize_text
from bazaar_radar.normalizer.locale_loader import load_locale
from bazaar_radar.research.bm25_prune import bm25_prune_markdown

_SKIP_EXTENSIONS: tuple[str, ...] = (
    ".pdf",
    ".zip",
    ".rar",
    ".7z",
    ".apk",
    ".exe",
    ".dmg",
    ".mp4",
    ".mp3",
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
)
_LOW_SIGNAL_DOMAINS: frozenset[str] = frozenset(
    {
        "pinterest.com",
        "www.pinterest.com",
        "instagram.com",
        "www.instagram.com",
        "tiktok.com",
        "www.tiktok.com",
        "facebook.com",
        "www.facebook.com",
    }
)
_DIGIT_TOKEN_RE = re.compile(r"\d+")


def _search_cache_key(query: str, locale: str, locales_dir: Path | None = None) -> str:
    base = build_canonical_cache_key(query, locale=locale, locales_dir=locales_dir)
    nums = "-".join(sorted(set(_DIGIT_TOKEN_RE.findall(normalize_text(query)))))
    if not nums:
        return base
    num_hash = hashlib.blake2b(nums.encode("utf-8"), digest_size=4).hexdigest()
    return f"{base}:{num_hash}"


def _clean_and_rank_hits(
    raw_hits: list[dict[str, str]],
    query: str,
    *,
    fetch_top: int,
) -> list[dict[str, str]]:
    """Deduplicate `#fragment`, drop binaries/social noise, and rank official/spec matches first."""
    q_tokens = [tok for tok in normalize_text(query).split() if len(tok) >= 2]
    seen_urls: set[str] = set()
    scored: list[tuple[int, int, dict[str, str]]] = []

    for idx, hit in enumerate(raw_hits):
        raw_url = str(hit.get("url", "")).strip()
        if not raw_url:
            continue
        clean_url = urldefrag(raw_url).url
        if clean_url in seen_urls:
            continue
        parsed = urlparse(clean_url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            continue
        host = parsed.netloc.lower()
        if host in _LOW_SIGNAL_DOMAINS:
            continue
        path_lower = parsed.path.lower()
        if path_lower.endswith(_SKIP_EXTENSIONS):
            continue

        seen_urls.add(clean_url)
        title = str(hit.get("title", "")).strip() or host
        snippet = str(hit.get("snippet", "")).strip()

        tier = 1
        host_norm = normalize_text(host.replace(".", " ").replace("-", " "))
        title_norm = normalize_text(title)
        # Boost brand/model domains and technical review/spec pages
        if any(tok in host_norm for tok in q_tokens if len(tok) >= 3):
            tier = 3
        elif any(
            kw in title_norm or kw in path_lower
            for kw in ("review", "spec", "manual", "بررسی", "مشخصات", "نقد")
        ):
            tier = 2

        scored.append((tier, -idx, {"url": clean_url, "title": title, "snippet": snippet}))

    scored.sort(reverse=True)
    return [entry for _, _, entry in scored[: max(1, fetch_top)]]


class MetaSearchSourceProvider:
    """Zero-API search & fetch provider (1A: local SearXNG JSON -> 1B: opt-in ddgs fallback)."""

    def __init__(
        self,
        *,
        searxng_url: str | None = None,
        enable_ddgs_fallback: bool | None = None,
        proxy: str | None = None,
        fetcher: SafeFetcher | None = None,
        searxng_transport: httpx.AsyncBaseTransport | None = None,
        fetch_top: int = 4,
        max_page_chars: int = 4500,
        cache_max_entries: int = 2048,
        positive_cache_ttl_s: float = 21600.0,
        empty_cache_ttl_s: float = 1800.0,
        ddgs_min_interval_s: float = 1.6,
        ddgs_cooldown_s: float = 300.0,
        provider_id: str = "metasearch",
        supported_locales: frozenset[str] = frozenset({"en", "fa"}),
        locales_dir: Path | None = None,
    ) -> None:
        settings = get_settings()
        raw_sx = searxng_url if searxng_url is not None else settings.searxng_url
        self._searxng_url = raw_sx.rstrip("/") if raw_sx else None
        self._enable_ddgs = (
            enable_ddgs_fallback
            if enable_ddgs_fallback is not None
            else settings.enable_ddgs_fallback
        )
        self._proxy = proxy if proxy is not None else settings.outbound_proxy
        self._fetcher = fetcher or SafeFetcher()
        self._searxng_transport = searxng_transport
        self._fetch_top = max(1, fetch_top)
        self._max_page_chars = max(500, max_page_chars)
        self._cache_max = max(16, cache_max_entries)
        self._pos_ttl = max(1.0, positive_cache_ttl_s)
        self._empty_ttl = max(1.0, empty_cache_ttl_s)
        self._ddgs_interval = max(0.0, ddgs_min_interval_s)
        self._ddgs_cooldown_s = max(0.0, ddgs_cooldown_s)
        self._provider_id = provider_id
        self._supported_locales = supported_locales
        self._locales_dir = locales_dir

        self._search_cache: OrderedDict[str, tuple[float, list[dict[str, str]]]] = OrderedDict()
        self._ddgs_next_slot = 0.0
        self._ddgs_cooldown_until = 0.0

    @property
    def provider_id(self) -> str:
        return self._provider_id

    @property
    def supported_locales(self) -> frozenset[str]:
        return self._supported_locales

    def _cache_get(self, key: str) -> tuple[bool, list[dict[str, str]]]:
        entry = self._search_cache.get(key)
        if entry is None:
            return False, []
        expires_at, hits = entry
        if time.monotonic() > expires_at:
            self._search_cache.pop(key, None)
            return False, []
        self._search_cache.move_to_end(key)
        return True, list(hits)

    def _cache_put(self, key: str, hits: list[dict[str, str]]) -> None:
        ttl = self._pos_ttl if hits else self._empty_ttl
        self._search_cache[key] = (time.monotonic() + ttl, list(hits))
        self._search_cache.move_to_end(key)
        while len(self._search_cache) > self._cache_max:
            self._search_cache.popitem(last=False)

    async def _query_searxng(self, query: str, locale: str, limit: int) -> list[dict[str, str]]:
        if not self._searxng_url:
            return []
        endpoint = f"{self._searxng_url}/search"
        # trust_env=False prevents host HTTP_PROXY variables from hijacking local 127.0.0.1 SearXNG
        async with httpx.AsyncClient(
            timeout=6.0,
            trust_env=False,
            follow_redirects=False,
            transport=self._searxng_transport,
        ) as client:
            try:
                resp = await client.get(
                    endpoint,
                    params={
                        "q": query,
                        "format": "json",
                        "language": "fa-IR" if locale == "fa" else "en-US",
                    },
                )
                resp.raise_for_status()
                payload = resp.json()
            except (httpx.HTTPError, ValueError) as exc:
                raise RuntimeError(f"SearXNG request failed ({type(exc).__name__})") from exc

        raw_results = payload.get("results") if isinstance(payload, dict) else None
        if not isinstance(raw_results, list):
            raise RuntimeError("Invalid SearXNG results")
        hits: list[dict[str, str]] = []
        for item in raw_results[: max(limit, 20)]:
            if not isinstance(item, dict):
                continue
            url = str(item.get("url", "")).strip()
            if url:
                hits.append(
                    {
                        "url": url,
                        "title": str(item.get("title", "")).strip(),
                        "snippet": str(item.get("content", "")).strip(),
                    }
                )
        return hits

    async def _query_ddgs_fallback(self, query: str, limit: int) -> list[dict[str, str]]:
        if not self._enable_ddgs:
            return []
        now = time.monotonic()
        if now < self._ddgs_cooldown_until:
            raise RuntimeError("ddgs temporarily unavailable during cooldown")
        if importlib.util.find_spec("ddgs") is None:
            raise RuntimeError("Install bazaar-radar[search] or configure SearXNG")

        jitter = (secrets.randbelow(400) / 1000.0) if self._ddgs_interval > 0 else 0.0
        scheduled = max(now, self._ddgs_next_slot)
        self._ddgs_next_slot = scheduled + self._ddgs_interval + jitter
        if scheduled > now:
            await asyncio.sleep(scheduled - now)

        def _sync_ddgs() -> list[dict[str, str]]:
            ddgs_mod = __import__("ddgs", fromlist=["DDGS"])
            ddgs_cls = ddgs_mod.DDGS
            kwargs: dict[str, Any] = {"timeout": 8}
            if self._proxy:
                kwargs["proxy"] = self._proxy
            rows = ddgs_cls(**kwargs).text(query, max_results=min(limit, 15))
            out: list[dict[str, str]] = []
            for row in rows or []:
                if isinstance(row, dict) and row.get("href"):
                    out.append(
                        {
                            "url": str(row["href"]).strip(),
                            "title": str(row.get("title", "")).strip(),
                            "snippet": str(row.get("body", "")).strip(),
                        }
                    )
            return out

        try:
            return await asyncio.to_thread(_sync_ddgs)
        except Exception as exc:
            if self._ddgs_cooldown_s > 0:
                self._ddgs_cooldown_until = time.monotonic() + self._ddgs_cooldown_s
            raise RuntimeError(f"ddgs returned no usable response ({type(exc).__name__})") from exc

    async def search_urls(
        self, query: str, locale: str = "en", limit: int = 15
    ) -> list[dict[str, str]]:
        """Return ranked candidate URLs from cache -> SearXNG (1A) -> optional ddgs (1B)."""
        if limit <= 0:
            return []
        key = _search_cache_key(query, locale, locales_dir=self._locales_dir)
        key = f"{key}:{limit}"
        cached_ok, cached_hits = self._cache_get(key)
        if cached_ok:
            return _clean_and_rank_hits(cached_hits, query, fetch_top=min(limit, self._fetch_top))

        try:
            hits = await self._query_searxng(query, locale, limit)
        except RuntimeError:
            if not self._enable_ddgs:
                raise
            hits = []
        if not hits:
            hits = await self._query_ddgs_fallback(query, limit)

        self._cache_put(key, hits)
        return _clean_and_rank_hits(hits, query, fetch_top=min(limit, self._fetch_top))

    async def fetch_recent(
        self,
        query: str,
        locale: str,
        window_days: int = 30,
        limit: int = 15,
    ) -> list[dict[str, Any]]:
        if locale not in self._supported_locales:
            return []
        _ = window_days
        candidates = await self.search_urls(query, locale=locale, limit=limit)
        if not candidates:
            return []

        pack = load_locale(locale, self._locales_dir)
        caveat_terms: list[str] = [
            str(x) for x in pack.slop_patterns.get("caveat_signals", [])[:12]
        ]

        async def _safe_fetch_one(idx: int, hit: dict[str, str]) -> dict[str, Any] | None:
            try:
                doc = await self._fetcher.fetch(hit["url"])
            except BazaarRadarError:
                return None
            if doc.status_code >= 400:
                return None
            raw_text = doc.extracted_text or hit.get("snippet", "")
            if not raw_text.strip():
                return None
            header = format_structured_header(extract_structured_page_data(doc.raw_html))
            combined = f"{header}\n\n{raw_text}".strip() if header else raw_text
            pruned = bm25_prune_markdown(
                combined,
                query,
                extra_terms=caveat_terms,
                max_chars=self._max_page_chars,
            )
            title = hit.get("title") or urlparse(doc.final_url).netloc
            return {
                "doc_id": f"{self._provider_id}:{idx}:{doc.final_url}",
                "title": title,
                "text": pruned,
                "source_uri": doc.final_url,
                "published_at": doc.fetched_at.isoformat(),
                "engagement_count": 0,
                "provider_id": self._provider_id,
            }

        fetched = await asyncio.gather(
            *(_safe_fetch_one(idx, hit) for idx, hit in enumerate(candidates))
        )
        return [item for item in fetched if item is not None]
