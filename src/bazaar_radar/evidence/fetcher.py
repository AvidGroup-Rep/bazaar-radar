"""Async safe HTTP fetcher with per-hop async SSRF, robots.txt, rate limits & trafilatura."""

from __future__ import annotations

import asyncio
import importlib.util
import time
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx
import trafilatura
from pydantic import BaseModel, ConfigDict

from bazaar_radar.errors import BazaarRadarError, make_problem
from bazaar_radar.evidence.ssrf_guard import SSRFGuard

USER_AGENT = "BazaarRadarBot/0.1 (+https://github.com/AvidGroup-Rep/bazaar-radar)"

JsFallbackFn = Callable[[str, str], Awaitable[str]]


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
            return str(getattr(result, "markdown", "") or getattr(result, "cleaned_html", "") or "")
    except Exception:
        return ""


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
    """Async HTTP fetcher enforcing SSRFGuard on every redirect hop, robots.txt, and rate limits."""

    def __init__(
        self,
        *,
        ssrf_guard: SSRFGuard | None = None,
        max_concurrency: int = 8,
        max_redirects: int = 3,
        connect_timeout_s: float = 5.0,
        read_timeout_s: float = 10.0,
        per_domain_min_interval_s: float = 0.25,
        respect_robots: bool = True,
        enable_crawl4ai_fallback: bool = True,
        js_fallback: JsFallbackFn | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._guard = ssrf_guard or SSRFGuard()
        self._semaphore = asyncio.Semaphore(max_concurrency)
        self._max_redirects = max_redirects
        self._timeout = httpx.Timeout(
            connect=connect_timeout_s,
            read=read_timeout_s,
            write=5.0,
            pool=5.0,
        )
        self._per_domain_interval = per_domain_min_interval_s
        self._respect_robots = respect_robots
        self._enable_crawl4ai_fallback = enable_crawl4ai_fallback
        self._js_fallback: JsFallbackFn = js_fallback or _default_crawl4ai_fallback
        self._transport = transport
        self._domain_last_request: dict[str, float] = {}
        self._robots_cache: dict[str, RobotFileParser | None] = {}

    async def _enforce_domain_rate_limit(self, domain: str) -> None:
        if self._per_domain_interval <= 0:
            return
        now = time.monotonic()
        last = self._domain_last_request.get(domain)
        if last is not None:
            wait = self._per_domain_interval - (now - last)
            if wait > 0:
                await asyncio.sleep(wait)
        self._domain_last_request[domain] = time.monotonic()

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
                    rp.parse(resp.text.splitlines())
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

    async def fetch(self, url: str) -> FetchedDocument:
        """Fetch a public URL safely with non-blocking SSRF DNS checks and HTML extraction."""
        async with (
            self._semaphore,
            httpx.AsyncClient(
                timeout=self._timeout,
                headers={"User-Agent": USER_AGENT},
                follow_redirects=False,
                transport=self._transport,
            ) as client,
        ):
            current_url = url
            response: httpx.Response | None = None

            for hop in range(self._max_redirects + 1):
                await self._guard.validate_url_async(current_url)
                domain = urlparse(current_url).netloc.lower()
                await self._check_robots(client, current_url)
                await self._enforce_domain_rate_limit(domain)

                try:
                    response = await client.get(current_url, follow_redirects=False)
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

                if response.is_redirect and "location" in response.headers:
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
                    current_url = urljoin(current_url, response.headers["location"])
                    continue
                break

            if response is None:
                raise BazaarRadarError(
                    make_problem(
                        error_code="fetch_empty_response",
                        title="No HTTP response received",
                        status=502,
                        detail=f"No response was received when fetching '{url}'.",
                        next_step="Verify the URL and retry.",
                    )
                )

            raw_html = response.text
            content_type = response.headers.get("content-type", "")
            is_html = "html" in content_type.lower() or "<html" in raw_html[:500].lower()
            if is_html:
                extracted = await asyncio.to_thread(trafilatura.extract, raw_html) or ""
                if not extracted.strip() and self._enable_crawl4ai_fallback:
                    extracted = await self._js_fallback(current_url, raw_html)
            else:
                extracted = raw_html

            return FetchedDocument(
                final_url=current_url,
                status_code=response.status_code,
                content_type=content_type,
                raw_html=raw_html,
                extracted_text=extracted.strip(),
                fetched_at=datetime.now(UTC),
            )
