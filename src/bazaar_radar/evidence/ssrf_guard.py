"""Fail-closed SSRF guard validating URL schemes and resolved DNS IPs on every hop."""

from __future__ import annotations

import asyncio
import ipaddress
import socket
from collections.abc import Callable
from urllib.parse import urlparse

from bazaar_radar.errors import BazaarRadarError, make_problem

ResolverFn = Callable[[str, int | None], list[str]]


def _default_resolver(hostname: str, port: int | None) -> list[str]:
    infos = socket.getaddrinfo(hostname, port or 443, type=socket.SOCK_STREAM)
    ips: list[str] = []
    for info in infos:
        sockaddr = info[4]
        ip_str = str(sockaddr[0])
        if ip_str not in ips:
            ips.append(ip_str)
    return ips


class SSRFGuard:
    """Rejects non-HTTP(S) URLs and any hostname resolving to a non-global IP."""

    ALLOWED_SCHEMES = frozenset({"http", "https"})

    def __init__(self, resolver: ResolverFn | None = None) -> None:
        self._resolver: ResolverFn = resolver or _default_resolver

    def _parse_and_check_scheme(self, url: str) -> tuple[str, int | None, str | None]:
        parsed = urlparse(url.strip())
        if parsed.scheme.lower() not in self.ALLOWED_SCHEMES:
            raise BazaarRadarError(
                make_problem(
                    error_code="ssrf_invalid_scheme",
                    title="Blocked URL scheme",
                    status=400,
                    detail=f"URL scheme '{parsed.scheme}' is not allowed.",
                    next_step="Provide an http:// or https:// public URL.",
                )
            )
        hostname = parsed.hostname
        if not hostname:
            raise BazaarRadarError(
                make_problem(
                    error_code="ssrf_missing_host",
                    title="Missing URL hostname",
                    status=400,
                    detail="URL does not contain a valid hostname.",
                    next_step="Provide a complete public URL with a valid domain name.",
                )
            )
        try:
            literal_ip = str(ipaddress.ip_address(hostname))
        except ValueError:
            literal_ip = None
        return hostname, parsed.port, literal_ip

    @staticmethod
    def _validate_resolved_ips(
        url: str, hostname: str, resolved_ips: list[str]
    ) -> tuple[str, list[str]]:
        if not resolved_ips:
            raise BazaarRadarError(
                make_problem(
                    error_code="ssrf_empty_dns",
                    title="Empty DNS response (fail-closed)",
                    status=502,
                    detail=f"Hostname '{hostname}' returned no IP addresses.",
                    next_step="Verify DNS records for the target domain.",
                )
            )

        for ip_str in resolved_ips:
            ip_obj = ipaddress.ip_address(ip_str)
            effective_ip = (
                ip_obj.ipv4_mapped
                if isinstance(ip_obj, ipaddress.IPv6Address) and ip_obj.ipv4_mapped
                else ip_obj
            )
            if not effective_ip.is_global or effective_ip.is_multicast:
                raise BazaarRadarError(
                    make_problem(
                        error_code="ssrf_blocked_ip",
                        title="SSRF protection blocked non-global address",
                        status=403,
                        detail=(
                            f"Target '{hostname}' resolved to blocked non-global IP '{ip_str}'."
                        ),
                        next_step="Use only publicly routable internet URLs.",
                    )
                )

        return url, resolved_ips

    def validate_url(self, url: str) -> tuple[str, list[str]]:
        """Validate URL syntax, scheme, and all resolved IP addresses (sync, fail-closed)."""
        hostname, port, literal_ip = self._parse_and_check_scheme(url)
        if literal_ip is not None:
            resolved_ips = [literal_ip]
        else:
            try:
                resolved_ips = self._resolver(hostname, port)
            except OSError as exc:
                raise BazaarRadarError(
                    make_problem(
                        error_code="ssrf_dns_resolution_failed",
                        title="DNS resolution failed (fail-closed)",
                        status=502,
                        detail=f"Could not resolve hostname '{hostname}': {exc}",
                        next_step="Verify the domain is publicly resolvable and retry.",
                    )
                ) from exc
        return self._validate_resolved_ips(url, hostname, resolved_ips)

    async def validate_url_async(self, url: str) -> tuple[str, list[str]]:
        """Non-blocking async DNS validation offloading resolution off the event loop."""
        hostname, port, literal_ip = self._parse_and_check_scheme(url)
        if literal_ip is not None:
            resolved_ips = [literal_ip]
        else:
            try:
                resolved_ips = await asyncio.to_thread(self._resolver, hostname, port)
            except OSError as exc:
                raise BazaarRadarError(
                    make_problem(
                        error_code="ssrf_dns_resolution_failed",
                        title="DNS resolution failed (fail-closed)",
                        status=502,
                        detail=f"Could not resolve hostname '{hostname}': {exc}",
                        next_step="Verify the domain is publicly resolvable and retry.",
                    )
                ) from exc
        return self._validate_resolved_ips(url, hostname, resolved_ips)
