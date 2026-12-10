"""UCP (Universal Commerce Protocol) discovery manifest builder for GET /.well-known/ucp."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

from bazaar_radar.normalizer.locale_loader import list_available_locales

UCP_CAPABILITIES: tuple[str, ...] = (
    "bazaar_normalize_query",
    "bazaar_research_market",
    "bazaar_lint_feed",
    "bazaar_verify_offer_evidence",
    "bazaar_assess_regret",
    "bazaar_catalog_search",
    "bazaar_create_checkout_link",
    "bazaar_check_compatibility",
    "bazaar_audit_seo_geo",
)


class McpStreamableHttpDescriptor(BaseModel):
    """Streamable HTTP transport metadata inside the UCP manifest."""

    model_config = ConfigDict(strict=True, frozen=True)

    endpoint: str
    stateless_json: Literal[True] = True
    security_profile: Literal["MIOU-Safe-v1"] = "MIOU-Safe-v1"


class UcpSecurityInvariants(BaseModel):
    """Declared MIOU-Safe and deterministic invariants."""

    model_config = ConfigDict(strict=True, frozen=True)

    reads_browser_cookies: Literal[False] = False
    persists_uploaded_media: Literal[False] = False
    ssrf_fail_closed: Literal[True] = True
    deterministic_financial_math: Literal[True] = True


class UcpManifest(BaseModel):
    """Canonical schema for GET /.well-known/ucp."""

    model_config = ConfigDict(strict=True, frozen=True)

    ucp_version: Literal["2026-01"] = "2026-01"
    service: Literal["bazaar-radar"] = "bazaar-radar"
    license: Literal["Apache-2.0"] = "Apache-2.0"
    supported_locales: list[str]
    mcp_streamable_http: McpStreamableHttpDescriptor
    capabilities: list[str]
    security_invariants: UcpSecurityInvariants


def build_ucp_manifest(*, base_url: str = "") -> dict[str, Any]:
    """Build the /.well-known/ucp JSON discovery manifest."""
    prefix = base_url.rstrip("/")
    locales = list(list_available_locales()) or ["en", "fa"]
    manifest = UcpManifest(
        supported_locales=locales,
        mcp_streamable_http=McpStreamableHttpDescriptor(endpoint=f"{prefix}/mcp/"),
        capabilities=list(UCP_CAPABILITIES),
        security_invariants=UcpSecurityInvariants(),
    )
    return manifest.model_dump(mode="json")
