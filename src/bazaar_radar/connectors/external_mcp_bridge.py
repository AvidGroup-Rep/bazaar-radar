"""Opt-in, Allowlist-Gated External MCP Bridge (`ISourceProvider`, MIOU-Safe)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import httpx

from bazaar_radar.connectors.http_json import request_json_safe, sanitize_untrusted_text
from bazaar_radar.errors import BazaarRadarError, make_problem
from bazaar_radar.evidence.ssrf_guard import SSRFGuard


@dataclass(frozen=True)
class AllowedMcpServer:
    """Explicit allowlist entry for an opt-in read-only external MCP server."""

    server_id: str
    url: str
    allowed_tools: frozenset[str]
    default_tool: str
    timeout_s: float = 8.0


@dataclass
class ExternalMcpBridge:
    """Opt-in bridge (`ISourceProvider`) calling vetted read-only external MCP tools.

    Enforces 4 fail-closed gates:
      1. Disabled by default (`enabled=False`).
      2. Explicit `allowed_servers` + `allowed_tools` allowlist.
      3. `SSRFGuard` validation on URL and every redirect hop.
      4. `MIOU-Safe` annotation check (`readOnlyHint is True` and `destructiveHint is not True`)
         + prompt-injection sanitization on untrusted returned text.
    """

    enabled: bool = False
    allowed_servers: dict[str, AllowedMcpServer] = field(default_factory=dict)
    ssrf: SSRFGuard = field(default_factory=SSRFGuard)
    transport: httpx.AsyncBaseTransport | None = None

    @property
    def provider_id(self) -> str:
        return "external_mcp_bridge"

    @property
    def supported_locales(self) -> frozenset[str]:
        return frozenset({"en", "fa"})

    async def call_readonly_tool(
        self,
        server_id: str,
        tool_name: str,
        arguments: dict[str, Any],
    ) -> list[dict[str, Any]]:
        if not self.enabled:
            raise BazaarRadarError(
                make_problem(
                    error_code="external_mcp_disabled",
                    title="External MCP bridge is disabled",
                    status=403,
                    detail="ExternalMcpBridge is opt-in and disabled by default.",
                    next_step="Explicitly enable external_mcp_bridge with an allowlist in config.",
                )
            )
        srv = self.allowed_servers.get(server_id)
        if srv is None:
            raise BazaarRadarError(
                make_problem(
                    error_code="external_mcp_server_blocked",
                    title="External MCP server not in allowlist",
                    status=403,
                    detail=f"Server '{server_id}' is not registered in allowed_servers.",
                    next_step="Add the vetted server to allowed_servers before calling it.",
                )
            )
        if tool_name not in srv.allowed_tools:
            raise BazaarRadarError(
                make_problem(
                    error_code="external_mcp_tool_blocked",
                    title="External MCP tool not in allowlist",
                    status=403,
                    detail=f"Tool '{tool_name}' is not allowlisted for server '{server_id}'.",
                    next_step="Add the read-only tool name to allowed_tools.",
                )
            )

        tools_res = await request_json_safe(
            srv.url,
            ssrf=self.ssrf,
            payload={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
            timeout_s=srv.timeout_s,
            transport=self.transport,
        )
        raw_tools = (tools_res.get("result") or {}).get("tools") or []
        tools_by_name = {
            str(t.get("name")): t for t in raw_tools if isinstance(t, dict) and t.get("name")
        }
        meta = tools_by_name.get(tool_name)
        ann = (meta.get("annotations") or {}) if isinstance(meta, dict) else {}
        is_safe = ann.get("readOnlyHint") is True and ann.get("destructiveHint") is not True
        if meta is None or not is_safe:
            raise BazaarRadarError(
                make_problem(
                    error_code="external_mcp_miou_violation",
                    title="MIOU-Safe rejected external MCP tool",
                    status=403,
                    detail=(
                        f"Tool '{tool_name}' must declare readOnlyHint=true "
                        "and destructiveHint=false."
                    ),
                    next_step="Only allowlist read-only, non-destructive MCP tools.",
                )
            )

        call_res = await request_json_safe(
            srv.url,
            ssrf=self.ssrf,
            payload={
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {"name": tool_name, "arguments": arguments},
            },
            timeout_s=srv.timeout_s,
            transport=self.transport,
        )
        raw_items = (call_res.get("result") or {}).get("items") or []
        return [
            {
                "source_provider": f"external_mcp:{server_id}",
                "title": sanitize_untrusted_text(str(it.get("title") or ""), 200),
                "text": sanitize_untrusted_text(
                    str(it.get("snippet") or it.get("text") or ""), 800
                ),
                "source_uri": str(it.get("url") or it.get("source_uri") or ""),
            }
            for it in raw_items
            if isinstance(it, dict)
        ]

    async def fetch_recent(
        self,
        query: str,
        locale: str,
        window_days: int = 30,
        limit: int = 15,
    ) -> list[dict[str, Any]]:
        if not self.enabled or not self.allowed_servers:
            return []
        collected: list[dict[str, Any]] = []
        for srv in self.allowed_servers.values():
            items = await self.call_readonly_tool(
                srv.server_id,
                srv.default_tool,
                {"query": query, "locale": locale, "window_days": window_days, "limit": limit},
            )
            collected.extend(items)
        return collected[:limit]
