"""Security tests for fail-closed SSRFGuard and SafeFetcher redirect protection."""

from __future__ import annotations

import httpx
import pytest

from bazaar_radar.errors import BazaarRadarError
from bazaar_radar.evidence.fetcher import SafeFetcher
from bazaar_radar.evidence.ssrf_guard import SSRFGuard


@pytest.mark.parametrize(
    "blocked_url",
    [
        "http://127.0.0.1/admin",
        "http://10.0.0.1/internal",
        "http://172.16.0.5/meta",
        "http://192.168.1.1/router",
        "http://169.254.169.254/latest/meta-data/",
        "http://[::1]/secret",
        "http://[fc00::1]/ula",
        "http://[::ffff:127.0.0.1]/mapped",
        "file:///etc/passwd",
        "ftp://example.com/file",
    ],
)
def test_ssrf_guard_blocks_non_global_and_bad_schemes(blocked_url: str) -> None:
    guard = SSRFGuard(resolver=lambda host, port: ["93.184.216.34"])
    with pytest.raises(BazaarRadarError) as exc_info:
        guard.validate_url(blocked_url)
    assert exc_info.value.problem.status in {400, 403}


def test_ssrf_guard_blocks_dns_rebinding_to_private_ip() -> None:
    guard = SSRFGuard(resolver=lambda host, port: ["93.184.216.34", "10.0.0.8"])
    with pytest.raises(BazaarRadarError) as exc_info:
        guard.validate_url("https://rebind.example.com/offer")
    assert exc_info.value.problem.status == 403


def test_ssrf_guard_allows_public_ip() -> None:
    guard = SSRFGuard(resolver=lambda host, port: ["93.184.216.34"])
    url, ips = guard.validate_url("https://example.com/product")
    assert url == "https://example.com/product"
    assert ips == ["93.184.216.34"]


async def test_safe_fetcher_blocks_redirect_to_loopback() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        if request.url.path == "/redirect":
            return httpx.Response(302, headers={"location": "http://127.0.0.1/secret"})
        return httpx.Response(200, text="<html><body>ok</body></html>")

    guard = SSRFGuard(resolver=lambda host, port: ["93.184.216.34"])
    fetcher = SafeFetcher(
        ssrf_guard=guard,
        per_domain_min_interval_s=0.0,
        transport=httpx.MockTransport(handler),
    )
    with pytest.raises(BazaarRadarError) as exc_info:
        await fetcher.fetch("https://example.com/redirect")
    assert exc_info.value.problem.status == 403


async def test_safe_fetcher_respects_robots_txt() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /private/\n")
        return httpx.Response(200, text="<html><body>secret</body></html>")

    guard = SSRFGuard(resolver=lambda host, port: ["93.184.216.34"])
    fetcher = SafeFetcher(
        ssrf_guard=guard,
        per_domain_min_interval_s=0.0,
        transport=httpx.MockTransport(handler),
    )
    with pytest.raises(BazaarRadarError) as exc_info:
        await fetcher.fetch("https://example.com/private/page")
    assert exc_info.value.problem.status == 403
