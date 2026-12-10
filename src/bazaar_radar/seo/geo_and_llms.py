"""Deterministic GEO (AI-Citation) readiness scorer and /llms.txt generator/validator (< 0.2 ms)."""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from typing import Any
from urllib.parse import urlparse

import httpx
from pydantic import BaseModel, ConfigDict, Field

from bazaar_radar.evidence.ssrf_guard import SSRFGuard

_SCRIPT_JSONLD_RE = re.compile(
    r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.IGNORECASE | re.DOTALL,
)
_TAG_STRIP_RE = re.compile(r"<[^>]+>")
_SPEC_NUMBER_RE = re.compile(
    r"\b\d+(?:\.\d+)?\s*(?:w|watt|mah|gb|tb|ml|l|g|kg|mm|cm|m|hz|fps|%|وات|میل|گرم|گیگ|متر)\b",
    re.IGNORECASE,
)
_TABLE_OR_LIST_RE = re.compile(r"(?:<table\b|<dl\b|\|[^|\n]+\|[^|\n]+\|)", re.IGNORECASE)
_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")


class GeoReadinessReport(BaseModel):
    """Deterministic 0-100 AI-citation & GEO readiness report for a product/category page."""

    model_config = ConfigDict(strict=True, frozen=True)

    score: int = Field(ge=0, le=100)
    has_first_100w_facts: bool
    has_structured_spec_table: bool
    has_product_schema: bool
    has_return_and_shipping_schema: bool
    has_valid_product_highlights: bool
    missing_signals: list[str] = Field(default_factory=list)


class LlmsTxtValidationReport(BaseModel):
    """Validation result for a storefront /llms.txt document."""

    model_config = ConfigDict(strict=True, frozen=True)

    valid: bool
    link_count: int
    has_h1_title: bool
    has_summary_blockquote: bool
    issues: list[str] = Field(default_factory=list)


def _flatten_jsonld_nodes(html: str) -> list[dict[str, Any]]:
    nodes: list[dict[str, Any]] = []
    for raw in _SCRIPT_JSONLD_RE.findall(html):
        try:
            parsed = json.loads(raw.strip())
        except json.JSONDecodeError:
            continue
        stack: list[Any] = [parsed]
        while stack:
            cur = stack.pop()
            if isinstance(cur, list):
                stack.extend(cur)
            elif isinstance(cur, dict):
                nodes.append(cur)
                if isinstance(cur.get("@graph"), list):
                    stack.extend(cur["@graph"])
    return nodes


def score_page_geo_readiness(
    html_or_markdown: str,
    *,
    product_highlights: Sequence[str] = (),
) -> GeoReadinessReport:
    """Score a product/category page (0-100) for Google AI Mode & LLM citation readiness."""
    plain = _TAG_STRIP_RE.sub(" ", html_or_markdown)
    words = plain.split()
    first_100 = " ".join(words[:100])

    # 1. Factual spec density in first 100 words (25 pts)
    first_100_specs = len(_SPEC_NUMBER_RE.findall(first_100))
    has_first_100 = first_100_specs >= 2

    # 2. Machine-readable spec table / definition list (20 pts)
    has_table = bool(_TABLE_OR_LIST_RE.search(html_or_markdown))

    # 3. JSON-LD Product/ProductGroup + Brand + Offer + Review/Rating (25 pts)
    nodes = _flatten_jsonld_nodes(html_or_markdown)
    types: set[str] = set()
    has_return_policy = False
    has_shipping = False
    for node in nodes:
        t = node.get("@type")
        if isinstance(t, str):
            types.add(t)
        elif isinstance(t, list):
            types.update(str(x) for x in t)
        if "hasMerchantReturnPolicy" in node or t == "MerchantReturnPolicy":
            has_return_policy = True
        if "shippingDetails" in node or t == "OfferShippingDetails":
            has_shipping = True
        offers = node.get("offers")
        if isinstance(offers, dict):
            if "hasMerchantReturnPolicy" in offers:
                has_return_policy = True
            if "shippingDetails" in offers:
                has_shipping = True

    has_product_schema = bool(types & {"Product", "ProductGroup"})
    has_policy_schema = has_return_policy and has_shipping

    # 4. Google Merchant / AI Mode product_highlight quality (2-10 bullets, <= 150 chars) (15 pts)
    valid_hl = [h.strip() for h in product_highlights if 3 <= len(h.strip()) <= 150]
    has_valid_highlights = 2 <= len(valid_hl) <= 10

    score = 0
    missing: list[str] = []
    if has_first_100:
        score += 25
    else:
        missing.append("Add >= 2 concrete specs/numbers in the first 100 words for AI snippets.")
    if has_table:
        score += 20
    else:
        missing.append("Add a machine-readable HTML <table> or Markdown spec table.")
    if has_product_schema:
        score += 25
    else:
        missing.append("Embed valid schema.org Product or ProductGroup JSON-LD.")
    if has_policy_schema:
        score += 15
    else:
        missing.append("Include hasMerchantReturnPolicy and shippingDetails in JSON-LD.")
    if has_valid_highlights:
        score += 15
    else:
        missing.append("Provide 2-10 concise product_highlight bullets (<= 150 chars each).")

    return GeoReadinessReport(
        score=score,
        has_first_100w_facts=has_first_100,
        has_structured_spec_table=has_table,
        has_product_schema=has_product_schema,
        has_return_and_shipping_schema=has_policy_schema,
        has_valid_product_highlights=has_valid_highlights,
        missing_signals=missing,
    )


def generate_llms_txt(
    *,
    store_name: str,
    store_summary: str,
    base_url: str,
    categories: Sequence[tuple[str, str]] = (),
    policy_links: Sequence[tuple[str, str]] = (),
    include_agent_endpoints: bool = True,
) -> str:
    """Generate a clean, token-efficient storefront /llms.txt per llmstxt.org conventions."""
    root = base_url.rstrip("/")
    lines: list[str] = [
        f"# {store_name.strip()}",
        "",
        f"> {store_summary.strip()}",
        "",
    ]
    if include_agent_endpoints:
        lines.extend(
            [
                "## Agent & Commerce Endpoints",
                (
                    f"- [UCP Discovery Manifest]({root}/.well-known/ucp): "
                    "Machine-readable store capabilities and MCP endpoint."
                ),
                (
                    f"- [OpenAI ACP Product Feed]({root}/wp-json/bazaar-radar/v1/acp-feed): "
                    "Cached, paginated product catalog feed."
                ),
                "",
            ]
        )
    if categories:
        lines.append("## Top Categories")
        for name, url in categories[:30]:
            lines.append(f"- [{name.strip()}]({url.strip()})")
        lines.append("")
    if policy_links:
        lines.append("## Store Policies")
        for label, url in policy_links[:10]:
            lines.append(f"- [{label.strip()}]({url.strip()})")
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def validate_llms_txt(content: str) -> LlmsTxtValidationReport:
    """Validate /llms.txt structure, H1 header, summary blockquote, and link hygiene (< 0.05 ms)."""
    lines = [ln.strip() for ln in content.splitlines() if ln.strip()]
    issues: list[str] = []

    has_h1 = any(ln.startswith("# ") and len(ln) > 2 for ln in lines[:5])
    if not has_h1:
        issues.append("Missing top-level '# Store Name' H1 heading near top of /llms.txt.")

    has_quote = any(ln.startswith("> ") and len(ln) > 4 for ln in lines[:10])
    if not has_quote:
        issues.append("Missing concise '> summary' blockquote describing the storefront.")

    links = _MD_LINK_RE.findall(content)
    seen_urls: set[str] = set()
    for _label, url in links:
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            issues.append(f"Invalid link URL in /llms.txt: {url}")
        if url in seen_urls:
            issues.append(f"Duplicate URL in /llms.txt: {url}")
        seen_urls.add(url)

    if len(links) == 0:
        issues.append("No Markdown links found in /llms.txt.")

    return LlmsTxtValidationReport(
        valid=len(issues) == 0,
        link_count=len(links),
        has_h1_title=has_h1,
        has_summary_blockquote=has_quote,
        issues=issues,
    )


async def check_llms_txt_links(
    content: str,
    *,
    timeout_seconds: float = 5.0,
    ssrf_guard: SSRFGuard | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> list[tuple[str, int]]:
    """Opt-in async CI check verifying every URL in /llms.txt returns HTTP 200 OK."""
    guard = ssrf_guard or SSRFGuard()
    urls = list(dict.fromkeys(url for _label, url in _MD_LINK_RE.findall(content)))
    broken: list[tuple[str, int]] = []
    if not urls:
        return broken

    async with httpx.AsyncClient(
        timeout=timeout_seconds,
        follow_redirects=False,
        transport=transport,
    ) as client:
        for url in urls:
            if transport is None:
                await guard.validate_url_async(url)
            try:
                resp = await client.head(url)
                if resp.status_code == 405:
                    resp = await client.get(url)
                if resp.status_code != 200:
                    broken.append((url, resp.status_code))
            except httpx.HTTPError:
                broken.append((url, 0))
    return broken
