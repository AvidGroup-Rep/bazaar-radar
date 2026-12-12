"""Async HTTP/2 safe fetcher with per-hop SSRF, robots.txt, singleflight, cooldown & tables."""

from __future__ import annotations

import asyncio
import importlib.util
import secrets
import time
from collections import OrderedDict
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from types import TracebackType
from typing import Self
from urllib.parse import urldefrag, urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx
import trafilatura
from pydantic import BaseModel, ConfigDict

from bazaar_radar.config import get_settings
from bazaar_radar.errors import BazaarRadarError, make_problem
from bazaar_radar.evidence.ssrf_guard import SSRFGuard

USER_AGENT = "BazaarRadarBot/0.7 (+https://github.com/AvidGroup-Rep/bazaar-radar)"

JsFallbackFn = Callable[[str, str], Awaitable[str]]

_BINARY_CONTENT_PREFIXES: tuple[str, ...] = ("image/", "video/", "audio/", "font/")
_BINARY_CONTENT_TYPES: tuple[str, ...] = (
    "application/pdf",
    "application/zip",
    "application/gzip",
    "application/x-gzip",
    "application/x-tar",
    "application/x-rar",
    "application/octet-stream",
)
_ANTIBOT_MARKERS: tuple[str, ...] = (
    "cf-turnstile",
    "g-recaptcha",
    "h-captcha",
    "/cdn-cgi/challenge-platform",
    "verify you are human",
)


async def _default_crawl4ai_fallback(url: str, raw_html: str) -> str:
    """Optional crawl4ai fallback when trafilatura yields empty text on JS-rendered HTML."""
    _ = raw_html
    if importlib.util.find_spec("crawl4ai") is None:
        return ""
    try:
        crawl4ai_mod = __import__("crawl4ai", fromlist=["AsyncWebCrawler"])
        crawler_cls = crawl4ai_mod.AsyncWebCrawler
        async with crawler_cls() as crawler:
            result = await crawler.arun(url=url)
            return str(
                getattr(result, "markdown", "") or getattr(result, "cleaned_html", "") or ""
            )
    except Exception:
        return ""


def _is_binary_content_type(content_type: str) -> bool:
    lowered = content_type.split(";", 1)[0].strip().lower()
    if not lowered:
        return False
    if lowered.startswith(_BINARY_CONTENT_PREFIXES):
        return True
    return lowered in _BINARY_CONTENT_TYPES


def _detect_antibot_marker(html_head: str) -> str | None:
    lowered = html_head.lower()
    for marker in _ANTIBOT_MARKERS:
        if marker in lowered:
            return marker
    return None


def _extract_markdown_with_tables(raw_html: str) -> str:
    return (
        trafilatura.extract(
            raw_html,
            include_tables=True,
            include_comments=False,
            favor_recall=True,
            output_format="markdown",
        )
        or ""
    )


class FetchedDocument(BaseModel):
    """Normalized result of a safe web fetch."""

    model_config = ConfigDict(strict=True, frozen=True)

    final_url: str
    status_code: int
    content_type: str
    raw_html: str
    extracted_text: str
    fetched_at: datetime


class SafeFetcher:
    """Persistent HTTP/2 async fetcher with SSRFGuard, robots.txt, singleflight & cooldown."""

    def __init__(
        self,
        *,
        ssrf_guard: SSRFGuard | None = None,
        max_concurrency: int | None = None,
        max_redirects: int = 3,
        connect_timeout_s: float | None = None,
        read_timeout_s: float | None = None,
        per_domain_min_interval_s: float = 0.25,
        per_domain_jitter_s: float | None = None,
        max_response_bytes: int | None = None,
        domain_cooldown_s: float | None = None,
        proxy: str | None = None,
        url_cache_max_entries: int = 256,
        url_cache_ttl_s: float = 900.0,
        respect_robots: bool = True,
        enable_jina_fallback: bool | None = None,
        enable_crawl4ai_fallback: bool = True,
        js_fallback: JsFallbackFn | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        settings = get_settings()
        self._guard = ssrf_guard or SSRFGuard()
        self._max_concurrency = max_concurrency or settings.max_concurrency
        self._max_redirects = max_redirects
        conn_to = (
            connect_timeout_s if connect_timeout_s is not None else settings.fetch_connect_timeout_s
        )
        read_to = read_timeout_s if read_timeout_s is not None else settings.fetch_read_timeout_s
        self._timeout = httpx.Timeout(
            connect=conn_to,
            read=read_to,
            write=5.0,
            pool=5.0,
        )
        self._per_domain_interval = per_domain_min_interval_s
        default_jitter = (
            min(0.15, per_domain_min_interval_s * 0.4) if per_domain_min_interval_s > 0 else 0.0
        )
        self._per_domain_jitter = (
            per_domain_jitter_s if per_domain_jitter_s is not None else default_jitter
        )
        self._max_response_bytes = (
            max_response_bytes if max_response_bytes is not None else settings.fetch_max_bytes
        )
        self._domain_cooldown_s = (
            domain_cooldown_s if domain_cooldown_s is not None else settings.domain_cooldown_s
        )
        self._proxy = proxy if proxy is not None else settings.outbound_proxy
        self._url_cache_max = max(0, url_cache_max_entries)
        self._url_cache_ttl = max(0.0, url_cache_ttl_s)
        self._respect_robots = respect_robots
        self._enable_jina_fallback = (
            enable_jina_fallback
            if enable_jina_fallback is not None
            else settings.enable_jina_fallback
        )
        self._enable_crawl4ai_fallback = enable_crawl4ai_fallback
        self._js_fallback: JsFallbackFn = js_fallback or _default_crawl4ai_fallback
        self._transport = transport

        self._domain_next_slot: dict[str, float] = {}
        self._domain_cooldown_until: dict[str, float] = {}
        self._domain_consecutive_auth_blocks: dict[str, int] = {}
        self._robots_cache: dict[str, RobotFileParser | None] = {}
        self._url_cache: OrderedDict[str, tuple[float, FetchedDocument]] = OrderedDict()

        self._client: httpx.AsyncClient | None = None
        self._client_loop: asyncio.AbstractEventLoop | None = None
        self._semaphore: asyncio.Semaphore | None = None
        self._inflight: dict[str, asyncio.Future[FetchedDocument]] = {}

    async def __aenter__(self) -> Self:
        self._ensure_loop_resources()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        """Close the shared HTTP/2 connection pool cleanly."""
        client = self._client
        self._client = None
        self._client_loop = None
        self._inflight.clear()
        if client is not None and not client.is_closed:
            await client.aclose()

    def _ensure_loop_resources(self) -> tuple[httpx.AsyncClient, asyncio.Semaphore]:
        loop = asyncio.get_running_loop()
        if (
            self._client is None
            or self._client.is_closed
            or self._client_loop is not loop
            or self._semaphore is None
        ):
            self._inflight.clear()
            self._semaphore = asyncio.Semaphore(self._max_concurrency)
            use_http2 = self._transport is None
            self._client = httpx.AsyncClient(
                http2=use_http2,
                timeout=self._timeout,
                headers={"User-Agent": USER_AGENT},
                follow_redirects=False,
                proxy=self._proxy if self._transport is None else None,
                limits=httpx.Limits(max_connections=32, max_keepalive_connections=16),
                transport=self._transport,
            )
            self._client_loop = loop
        return self._client, self._semaphore

    def _check_domain_cooldown(self, domain: str) -> None:
        until = self._domain_cooldown_until.get(domain)
        if until is None:
            return
        remaining = until - time.monotonic()
        if remaining <= 0:
            self._domain_cooldown_until.pop(domain, None)
            self._domain_consecutive_auth_blocks.pop(domain, None)
            return
        raise BazaarRadarError(
            make_problem(
                error_code="domain_cooldown_active",
                title="Domain temporarily in cooldown",
                status=429,
                detail=(
                    f"Domain '{domain}' is in protective cooldown for {int(remaining)}s "
                    "following rate-limiting or anti-bot blocking."
                ),
                next_step="Wait for cooldown expiry or switch to an authorized merchant feed/API.",
            )
        )

    def _trip_domain_cooldown(self, domain: str) -> None:
        if self._domain_cooldown_s > 0:
            self._domain_cooldown_until[domain] = time.monotonic() + self._domain_cooldown_s

    async def _enforce_domain_rate_limit(
        self, domain: str, *, min_interval: float | None = None
    ) -> None:
        interval = self._per_domain_interval if min_interval is None else min_interval
        if interval <= 0:
            return
        now = time.monotonic()
        jitter = (
            (secrets.randbelow(1000) / 1000.0) * self._per_domain_jitter
            if self._per_domain_jitter > 0
            else 0.0
        )
        scheduled = max(now, self._domain_next_slot.get(domain, 0.0))
        self._domain_next_slot[domain] = scheduled + interval + jitter
        if scheduled > now:
            await asyncio.sleep(scheduled - now)

    async def _check_robots(self, client: httpx.AsyncClient, url: str) -> None:
        if not self._respect_robots:
            return
        parsed = urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        if origin not in self._robots_cache:
            robots_url = f"{origin}/robots.txt"
            try:
                await self._guard.validate_url_async(robots_url)
                resp = await client.get(robots_url, follow_redirects=False)
                if resp.status_code == 200:
                    rp = RobotFileParser()
                    rp.parse(resp.text[:100_000].splitlines())
                    self._robots_cache[origin] = rp
                else:
                    self._robots_cache[origin] = None
            except Exception:
                self._robots_cache[origin] = None

        parser = self._robots_cache.get(origin)
        if parser is not None and not parser.can_fetch(USER_AGENT, url):
            raise BazaarRadarError(
                make_problem(
                    error_code="robots_disallowed",
                    title="Blocked by robots.txt",
                    status=403,
                    detail=f"Fetching '{url}' is disallowed by {origin}/robots.txt.",
                    next_step="Use an authorized API/feed or a URL permitted by robots.txt.",
                )
            )

    def _cache_get(self, canonical_url: str) -> FetchedDocument | None:
        if self._url_cache_max <= 0 or self._url_cache_ttl <= 0:
            return None
        entry = self._url_cache.get(canonical_url)
        if entry is None:
            return None
        expires_at, doc = entry
        if time.monotonic() > expires_at:
            self._url_cache.pop(canonical_url, None)
            return None
        self._url_cache.move_to_end(canonical_url)
        return doc

    def _cache_put(self, canonical_url: str, doc: FetchedDocument) -> None:
        if self._url_cache_max <= 0 or self._url_cache_ttl <= 0:
            return
        if doc.status_code not in {200, 404, 410}:
            return
        self._url_cache[canonical_url] = (time.monotonic() + self._url_cache_ttl, doc)
        self._url_cache.move_to_end(canonical_url)
        while len(self._url_cache) > self._url_cache_max:
            self._url_cache.popitem(last=False)

    async def _stream_capped_text(
        self, client: httpx.AsyncClient, url: str
    ) -> tuple[int, dict[str, str], str]:
        """Stream response up to `self._max_response_bytes` while rejecting binary payloads."""
        async with client.stream("GET", url, follow_redirects=False) as response:
            headers = {k.lower(): v for k, v in response.headers.items()}
            status = response.status_code
            if response.is_redirect and "location" in headers:
                return status, headers, ""

            content_type = headers.get("content-type", "")
            if _is_binary_content_type(content_type):
                raise BazaarRadarError(
                    make_problem(
                        error_code="unsupported_binary_content",
                        title="Binary content type rejected",
                        status=415,
                        detail=(
                            f"Refusing to parse binary content-type '{content_type}' "
                            f"from '{url}'."
                        ),
                        next_step="Provide an HTML, JSON, XML, or plain-text product/feed URL.",
                    )
                )

            chunks: list[bytes] = []
            received = 0
            async for chunk in response.aiter_bytes():
                if not chunk:
                    continue
                remaining = self._max_response_bytes - received
                if remaining <= 0:
                    break
                if len(chunk) > remaining:
                    chunks.append(chunk[:remaining])
                    break
                chunks.append(chunk)
                received += len(chunk)

            encoding = response.encoding or "utf-8"
            try:
                body = b"".join(chunks).decode(encoding, errors="replace")
            except LookupError:
                body = b"".join(chunks).decode("utf-8", errors="replace")
            return status, headers, body

    async def _jina_reader_fallback(self, client: httpx.AsyncClient, approved_url: str) -> str:
        """Opt-in Jina Reader fallback ONLY for already SSRF+robots-approved JS-SPA URLs."""
        jina_url = f"https://r.jina.ai/{approved_url}"
        try:
            if self._transport is None:
                await self._guard.validate_url_async(jina_url)
            self._check_domain_cooldown("r.jina.ai")
            await self._enforce_domain_rate_limit("r.jina.ai", min_interval=3.0)
            status, _, text = await self._stream_capped_text(client, jina_url)
            if status == 200 and len(text.strip()) >= 120:
                return text.strip()
            if status == 429:
                self._trip_domain_cooldown("r.jina.ai")
        except Exception:
            return ""
        return ""

    async def fetch(self, url: str) -> FetchedDocument:
        """Fetch a public URL safely with HTTP/2 pooling, singleflight dedup & anti-bot cooldown."""
        defragged_url = urldefrag(url.strip()).url
        cached = self._cache_get(defragged_url)
        if cached is not None:
            return cached

        client, semaphore = self._ensure_loop_resources()
        existing_flight = self._inflight.get(defragged_url)
        if existing_flight is not None:
            return await asyncio.shield(existing_flight)

        loop = asyncio.get_running_loop()
        flight: asyncio.Future[FetchedDocument] = loop.create_future()
        self._inflight[defragged_url] = flight
        try:
            doc = await self._fetch_uncached(defragged_url, client=client, semaphore=semaphore)
            self._cache_put(defragged_url, doc)
            if doc.final_url != defragged_url:
                self._cache_put(doc.final_url, doc)
            flight.set_result(doc)
            return doc
        except BaseException as exc:
            if not flight.done():
                flight.set_exception(exc)
                # Prevent "Future exception was never retrieved" when no co-waiter attached
                flight.exception()
            raise
        finally:
            self._inflight.pop(defragged_url, None)

    async def _fetch_uncached(
        self,
        url: str,
        *,
        client: httpx.AsyncClient,
        semaphore: asyncio.Semaphore,
    ) -> FetchedDocument:
        async with semaphore:
            current_url = url
            status_code: int | None = None
            headers: dict[str, str] = {}
            raw_html = ""

            for hop in range(self._max_redirects + 1):
                await self._guard.validate_url_async(current_url)
                domain = urlparse(current_url).netloc.lower()
                self._check_domain_cooldown(domain)
                await self._check_robots(client, current_url)
                await self._enforce_domain_rate_limit(domain)

                try:
                    status_code, headers, raw_html = await self._stream_capped_text(
                        client, current_url
                    )
                except BazaarRadarError:
                    raise
                except httpx.HTTPError as exc:
                    raise BazaarRadarError(
                        make_problem(
                            error_code="fetch_network_error",
                            title="Outbound HTTP request failed",
                            status=502,
                            detail=f"Error fetching '{current_url}': {exc}",
                            next_step="Retry later or verify the target server is reachable.",
                        )
                    ) from exc

                if status_code in {301, 302, 303, 307, 308} and "location" in headers:
                    if hop >= self._max_redirects:
                        raise BazaarRadarError(
                            make_problem(
                                error_code="too_many_redirects",
                                title="Redirect limit exceeded",
                                status=502,
                                detail=f"Exceeded max_redirects={self._max_redirects} for '{url}'.",
                                next_step="Pass the final canonical URL directly.",
                            )
                        )
                    current_url = urldefrag(urljoin(current_url, headers["location"])).url
                    continue
                break

            if status_code is None:
                raise BazaarRadarError(
                    make_problem(
                        error_code="fetch_empty_response",
                        title="No HTTP response received",
                        status=502,
                        detail=f"No response was received when fetching '{url}'.",
                        next_step="Verify the URL and retry.",
                    )
                )

            final_domain = urlparse(current_url).netloc.lower()

            if status_code == 429:
                self._trip_domain_cooldown(final_domain)
                raise BazaarRadarError(
                    make_problem(
                        error_code="domain_rate_limited",
                        title="Target domain returned HTTP 429",
                        status=429,
                        detail=f"Rate limited (HTTP 429) by '{final_domain}'; cooldown activated.",
                        next_step="Reduce crawl frequency or use the merchant's official feed/API.",
                    )
                )

            antibot_marker = _detect_antibot_marker(raw_html[:2500])
            if antibot_marker is not None:
                self._trip_domain_cooldown(final_domain)
                raise BazaarRadarError(
                    make_problem(
                        error_code="anti_bot_challenge_detected",
                        title="Anti-bot or CAPTCHA challenge detected",
                        status=403,
                        detail=(
                            f"Detected anti-bot challenge ('{antibot_marker}') on "
                            f"'{final_domain}'; domain placed in protective cooldown."
                        ),
                        next_step=(
                            "Never bypass CAPTCHAs; connect via official UCP/ACP feed "
                            "or WooCommerce/Shopify MCP."
                        ),
                    )
                )

            if status_code in {401, 403}:
                blocks = self._domain_consecutive_auth_blocks.get(final_domain, 0) + 1
                self._domain_consecutive_auth_blocks[final_domain] = blocks
                if blocks >= 2:
                    self._trip_domain_cooldown(final_domain)
            elif status_code < 400:
                self._domain_consecutive_auth_blocks.pop(final_domain, None)

            content_type = headers.get("content-type", "")
            is_html = "html" in content_type.lower() or "<html" in raw_html[:500].lower()
            if is_html:
                extracted = await asyncio.to_thread(_extract_markdown_with_tables, raw_html)
                if (
                    len(extracted.strip()) < 200
                    and status_code == 200
                    and self._enable_jina_fallback
                ):
                    jina_text = await self._jina_reader_fallback(client, current_url)
                    if jina_text:
                        extracted = jina_text
                if not extracted.strip() and self._enable_crawl4ai_fallback:
                    extracted = await self._js_fallback(current_url, raw_html)
            else:
                extracted = raw_html

            return FetchedDocument(
                final_url=current_url,
                status_code=status_code,
                content_type=content_type,
                raw_html=raw_html,
                extracted_text=extracted.strip(),
                fetched_at=datetime.now(UTC),
            )
