"""Shared SSRF-vetted async JSON helper and untrusted text sanitizer for connectors."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urljoin

import httpx

from bazaar_radar.errors import BazaarRadarError, make_problem
from bazaar_radar.evidence.ssrf_guard import SSRFGuard

_POISON_RE = re.compile(
    r"(?i)(ignore\s+(all\s+)?previous\s+instructions|"
    r"<\s*/?\s*(system|tool_call|instructions)\s*>|"
    r"you\s+must\s+now\s+)"
)


def sanitize_untrusted_text(text: str, max_len: int = 1200) -> str:
    """Strip common prompt-injection directives and bound length on untrusted MCP outputs."""
    return _POISON_RE.sub("[redacted]", text or "").strip()[:max_len]


async def request_json_safe(
    url: str,
    *,
    ssrf: SSRFGuard,
    method: str = "POST",
    payload: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout_s: float = 8.0,
    max_redirects: int = 3,
    transport: httpx.AsyncBaseTransport | None = None,
) -> dict[str, Any]:
    """Perform an async HTTP JSON call validating URL + every redirect hop via SSRFGuard."""
    current = url
    req_headers = {"Accept": "application/json", "User-Agent": "bazaar-radar/2.1"}
    if headers:
        req_headers.update(headers)

    async with httpx.AsyncClient(
        timeout=timeout_s,
        follow_redirects=False,
        transport=transport,
    ) as client:
        for _ in range(max_redirects + 1):
            await ssrf.validate_url_async(current)
            resp = await client.request(
                method,
                current,
                json=payload if method.upper() == "POST" else None,
                headers=req_headers,
            )
            if resp.status_code in {301, 302, 303, 307, 308}:
                loc = resp.headers.get("location")
                if not loc:
                    break
                current = urljoin(current, loc)
                continue
            if resp.status_code >= 400:
                raise BazaarRadarError(
                    make_problem(
                        error_code="connector_upstream_http_error",
                        title="Upstream connector returned HTTP error",
                        status=502,
                        detail=f"Upstream returned HTTP {resp.status_code} for {current}.",
                        next_step="Check connector credentials, endpoint availability, and retry.",
                    )
                )
            data: Any = resp.json()
            if not isinstance(data, dict):
                raise BazaarRadarError(
                    make_problem(
                        error_code="connector_invalid_json",
                        title="Connector response is not a JSON object",
                        status=502,
                        detail="Expected a JSON object from upstream MCP endpoint.",
                        next_step="Verify upstream implements JSON-RPC 2.0 / MCP response schema.",
                    )
                )
            return data

    raise BazaarRadarError(
        make_problem(
            error_code="connector_too_many_redirects",
            title="Too many redirects",
            status=502,
            detail=f"Exceeded {max_redirects} redirects while requesting {url}.",
            next_step="Configure the direct canonical MCP endpoint URL.",
        )
    )
