"""MIOU-Safe MCP Server exposing 7 annotated tools over Streamable HTTP (stateless JSON) & stdio."""

from __future__ import annotations

import base64
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from bazaar_radar import __version__
from bazaar_radar.config import get_settings
from bazaar_radar.evidence.prov_receipt import (
    create_purchase_mandate_draft,
    generate_ed25519_keypair,
    sign_decision_receipt,
    verify_decision_receipt,
)
from bazaar_radar.evidence.truth_verifier import TruthVerifier
from bazaar_radar.linter.models import FeedItemInput, LintReport
from bazaar_radar.linter.rules import lint_feed
from bazaar_radar.models import (
    ClaimStatus,
    CurrencyCode,
    EvidenceClaim,
    NormalizedMoney,
    PurchaseMandateDraft,
    SignedDecisionReceipt,
)
from bazaar_radar.normalizer.currency import parse_money
from bazaar_radar.normalizer.engine import NormalizedQuery, normalize_query
from bazaar_radar.plugins import discover_plugins
from bazaar_radar.ports.catalog_port import ICatalogProvider
from bazaar_radar.ports.source_port import ISourceProvider
from bazaar_radar.regret.analyzer import PriceHistorySummary, RegretAnalyzer, RegretAssessment
from bazaar_radar.research.orchestrator import ResearchOrchestrator, ResearchSummary
from bazaar_radar.research.providers.metasearch_provider import MetaSearchSourceProvider
from bazaar_radar.research.providers.rss_provider import RssSourceProvider
from bazaar_radar.research.providers.web_provider import WebSourceProvider

TOOL_NAMES: tuple[str, ...] = (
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


class EvidenceClaimInput(BaseModel):
    """MCP-friendly W3C PROV-O claim payload exposing full field schema to AI hosts."""

    model_config = ConfigDict(strict=False, frozen=True)

    claim_key: str = Field(min_length=1)
    status: ClaimStatus
    claim_label_i18n: dict[str, str] = Field(default_factory=dict)
    source_uri: HttpUrl | None = None
    observed_at: datetime | None = None
    expires_at: datetime | None = None
    confidence: float = Field(default=0.85, ge=0.0, le=1.0)


class OfferVerificationReceiptOutput(BaseModel):
    """Structured output for bazaar_verify_offer_evidence with Ed25519 SignedDecisionReceipt."""

    model_config = ConfigDict(strict=True, frozen=True)

    receipt: SignedDecisionReceipt
    public_key_b64: str = Field(min_length=1)
    signature_valid: bool
    reconciled_claims: list[EvidenceClaim]
    stale_claim_keys: list[str]
    conflicting_claim_keys: list[str]
    verified_ratio: float = Field(ge=0.0, le=1.0)


class CatalogSearchResult(BaseModel):
    """Structured output for bazaar_catalog_search."""

    model_config = ConfigDict(strict=True, frozen=True)

    marketplace_id: str | None
    normalized_query: str
    offers: list[dict[str, Any]]
    next_step: str | None = None


class CheckoutLinkResult(BaseModel):
    """Structured output for bazaar_create_checkout_link."""

    model_config = ConfigDict(strict=True, frozen=True)

    marketplace_id: str | None
    seller_key: str
    variant_id: str
    qty: int = Field(ge=1)
    checkout_url: str | None
    ap2_mandate_draft: PurchaseMandateDraft | None = None
    next_step: str | None = None


def _resolve_signing_keypair(signing_key_b64: str | None) -> tuple[str, str]:
    """Derive Ed25519 (private_b64, public_b64) from config or generate ephemeral session keys."""
    if signing_key_b64 and not signing_key_b64.startswith("YOUR_"):
        try:
            priv_bytes = base64.b64decode(signing_key_b64)
            priv = Ed25519PrivateKey.from_private_bytes(priv_bytes)
            pub_b64 = base64.b64encode(priv.public_key().public_bytes_raw()).decode("ascii")
            return signing_key_b64, pub_b64
        except ValueError:
            pass
    return generate_ed25519_keypair()


def create_mcp_server(
    *,
    catalog_provider: ICatalogProvider | None = None,
    source_providers: list[ISourceProvider] | None = None,
    signing_key_b64: str | None = None,
) -> MCPServer:
    """Create the MIOU-Safe Bazaar Radar MCPServer with all 9 strictly annotated tools."""
    settings = get_settings()
    if catalog_provider is None or source_providers is None:
        discovered_catalog, discovered_sources = discover_plugins().resolve_providers()
        if catalog_provider is None:
            catalog_provider = discovered_catalog
        if source_providers is None:
            source_providers = discovered_sources

    priv_key_b64, pub_key_b64 = _resolve_signing_keypair(
        signing_key_b64 if signing_key_b64 is not None else settings.signing_key_b64
    )

    mcp = MCPServer(
        name="bazaar-radar",
        title="Bazaar Radar — Multilingual Commerce Intelligence & Anti-Slop MCP Server",
        version=__version__,
        instructions=(
            "Deterministic multilingual commerce normalizer, merchant feed linter, "
            "anti-slop researcher, W3C PROV-O evidence verifier, and counterfactual regret engine."
        ),
    )

    @mcp.tool(
        name="bazaar_normalize_query",
        description=(
            "Normalize a multilingual commerce query (en/fa), expand colloquial synonyms via "
            "Aho-Corasick, and parse deterministic currency (IRT/IRR/USD/EUR)."
        ),
        annotations=ToolAnnotations(
            title="Normalize Commerce Query",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        structured_output=True,
    )
    def tool_normalize_query(query: str, locale: str = "en") -> NormalizedQuery:
        return normalize_query(query, locale=locale)

    @mcp.tool(
        name="bazaar_research_market",
        description=(
            "Run 30-day multi-source market research with 64-bit SimHash/MinHashLSH anti-slop "
            "deduplication and low-engagement/high-severity alert preservation."
        ),
        annotations=ToolAnnotations(
            title="Research Market (30-Day Anti-Slop)",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=True,
        ),
        structured_output=True,
    )
    async def tool_research_market(
        query: str,
        locale: str = "en",
        window_days: int = 30,
        rss_urls: list[str] | None = None,
        web_urls: list[str] | None = None,
        enable_web_search: bool = False,
    ) -> ResearchSummary:
        providers: list[ISourceProvider] = list(source_providers or [])
        if rss_urls:
            providers.append(RssSourceProvider(feed_urls=rss_urls))
        if web_urls:
            providers.append(WebSourceProvider(urls=web_urls))
        if enable_web_search or settings.searxng_url:
            providers.append(
                MetaSearchSourceProvider(
                    enable_ddgs_fallback=True if enable_web_search else None,
                )
            )
        orch = ResearchOrchestrator(providers)
        return await orch.research(query, locale=locale, window_days=window_days)

    @mcp.tool(
        name="bazaar_lint_feed",
        description=(
            "Deterministically lint merchant catalog items for 10x currency-scale outliers, "
            "missing required category specs, vague marketing claims, and stale prices."
        ),
        annotations=ToolAnnotations(
            title="Lint Merchant Feed",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=True,
        ),
        structured_output=True,
    )
    def tool_lint_feed(
        items: list[FeedItemInput],
        locale: str = "en",
        max_price_age_hours: int = 24,
        spec: Literal["ucp", "acp", "both"] = "ucp",
    ) -> LintReport:
        return lint_feed(
            items,
            locale=locale,
            max_price_age_hours=max_price_age_hours,
            spec=spec,
        )

    @mcp.tool(
        name="bazaar_verify_offer_evidence",
        description=(
            "Reconcile W3C PROV-O evidence claims across sources, enforce freshness TTLs, "
            "and emit an Ed25519-signed SignedDecisionReceipt."
        ),
        annotations=ToolAnnotations(
            title="Verify Offer Evidence (PROV-O Signed Receipt)",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=True,
        ),
        structured_output=True,
    )
    def tool_verify_offer_evidence(
        claims: list[EvidenceClaimInput],
        seller_key: str = "unknown-seller",
        variant_id: str = "unknown-variant",
        price_text: str = "$0",
        locale: str = "en",
        receipt_id: str | None = None,
        why_not: list[str] | None = None,
        commercial_disclosure: dict[str, bool | str] | None = None,
    ) -> OfferVerificationReceiptOutput:
        now = datetime.now(UTC)
        loc = locale.strip().lower()
        parsed = [
            EvidenceClaim(
                claim_key=c.claim_key,
                claim_label_i18n=c.claim_label_i18n or {loc: c.claim_key},
                status=c.status,
                source_uri=c.source_uri,
                observed_at=c.observed_at or now,
                expires_at=c.expires_at,
                confidence=c.confidence,
            )
            for c in claims
        ]
        report = TruthVerifier().reconcile(parsed, now=now)

        parsed_money = parse_money(price_text, locale=locale) or NormalizedMoney(
            amount_minor=0,
            currency="IRT" if locale.strip().lower() == "fa" else "USD",
            original_text=price_text or "0",
            confidence=0.5,
        )
        receipt = sign_decision_receipt(
            receipt_id=receipt_id or f"rcpt-{uuid.uuid4().hex[:12]}",
            locale=locale.strip().lower(),
            seller_key=seller_key,
            variant_id=variant_id,
            price=parsed_money,
            claims=report.reconciled_claims,
            why_not=list(why_not or []),
            commercial_disclosure=dict(
                commercial_disclosure or {"sponsored": False, "affiliate_disclosure": "none"}
            ),
            checked_at=now,
            private_key_b64=priv_key_b64,
        )
        sig_ok = verify_decision_receipt(receipt, pub_key_b64)
        return OfferVerificationReceiptOutput(
            receipt=receipt,
            public_key_b64=pub_key_b64,
            signature_valid=sig_ok,
            reconciled_claims=report.reconciled_claims,
            stale_claim_keys=report.stale_claim_keys,
            conflicting_claim_keys=report.conflicting_claim_keys,
            verified_ratio=report.verified_ratio,
        )

    @mcp.tool(
        name="bazaar_assess_regret",
        description=(
            "Compute deterministic counterfactual buy-now vs wait-for-drop regret score "
            "from a compact 30-day price distribution summary."
        ),
        annotations=ToolAnnotations(
            title="Assess Counterfactual Regret",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        structured_output=True,
    )
    def tool_assess_regret(
        current_price: float,
        min_30d: float,
        median_30d: float,
        std_dev_30d: float,
        active_sellers_count: int,
        observations_count: int = 10,
        locale: str = "en",
    ) -> RegretAssessment:
        summary = PriceHistorySummary(
            current_price=current_price,
            min_30d=min_30d,
            median_30d=median_30d,
            std_dev_30d=std_dev_30d,
            active_sellers_count=active_sellers_count,
            observations_count=observations_count,
        )
        return RegretAnalyzer().assess(summary, locale=locale)

    @mcp.tool(
        name="bazaar_catalog_search",
        description=(
            "Search normalized offers through the configured ICatalogProvider plugin "
            "(open-core port; zero proprietary coupling)."
        ),
        annotations=ToolAnnotations(
            title="Search Catalog Offers",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        structured_output=True,
    )
    async def tool_catalog_search(
        query: str,
        locale: str = "en",
        max_price_text: str | None = None,
        limit: int = 10,
    ) -> CatalogSearchResult:
        norm = normalize_query(query, locale=locale)
        max_money = parse_money(max_price_text, locale=locale) if max_price_text else None
        if catalog_provider is None:
            return CatalogSearchResult(
                marketplace_id=None,
                normalized_query=norm.expanded_text,
                offers=[],
                next_step=(
                    "Register an ICatalogProvider plugin under "
                    "entry-points group 'bazaar_radar.plugins' to enable live catalog search."
                ),
            )
        offers = await catalog_provider.search_offers(
            norm.expanded_text, max_money, limit=limit
        )
        return CatalogSearchResult(
            marketplace_id=catalog_provider.marketplace_id,
            normalized_query=norm.expanded_text,
            offers=offers,
        )

    @mcp.tool(
        name="bazaar_create_checkout_link",
        description=(
            "Generate a direct checkout link for a verified seller_key and variant_id "
            "via the configured ICatalogProvider plugin."
        ),
        annotations=ToolAnnotations(
            title="Create Checkout Link",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        structured_output=True,
    )
    async def tool_create_checkout_link(
        seller_key: str,
        variant_id: str,
        qty: int = 1,
        include_ap2_mandate_draft: bool = False,
        max_price_minor: int | None = None,
        currency: CurrencyCode = "USD",
        mandate_ttl_hours: int = 24,
    ) -> CheckoutLinkResult:
        mandate_draft: PurchaseMandateDraft | None = None
        if include_ap2_mandate_draft and max_price_minor is not None and max_price_minor >= 0:
            now = datetime.now(UTC)
            money = NormalizedMoney(
                amount_minor=max_price_minor,
                currency=currency,
                original_text=f"{max_price_minor} {currency}",
                confidence=1.0,
            )
            ephemeral_receipt = sign_decision_receipt(
                receipt_id=f"rcpt-{uuid.uuid4().hex[:12]}",
                locale="en",
                seller_key=seller_key,
                variant_id=variant_id,
                price=money,
                claims=[],
                why_not=[],
                commercial_disclosure={"sponsored": False},
                checked_at=now,
                private_key_b64=priv_key_b64,
            )
            mandate_draft = create_purchase_mandate_draft(
                ephemeral_receipt,
                mandate_id=f"mnd-{uuid.uuid4().hex[:12]}",
                max_price=money,
                expires_at=now + timedelta(hours=max(1, mandate_ttl_hours)),
                private_key_b64=priv_key_b64,
                requires_human_approval=True,
            )

        if catalog_provider is None:
            return CheckoutLinkResult(
                marketplace_id=None,
                seller_key=seller_key,
                variant_id=variant_id,
                qty=qty,
                checkout_url=None,
                ap2_mandate_draft=mandate_draft,
                next_step=(
                    "Register an ICatalogProvider plugin under "
                    "entry-points group 'bazaar_radar.plugins' to generate checkout links."
                ),
            )
        url = await catalog_provider.create_checkout_link(seller_key, variant_id, qty=qty)
        return CheckoutLinkResult(
            marketplace_id=catalog_provider.marketplace_id,
            seller_key=seller_key,
            variant_id=variant_id,
            qty=qty,
            checkout_url=url,
            ap2_mandate_draft=mandate_draft,
        )

    @mcp.tool(
        name="bazaar_check_compatibility",
        description=(
            "Check electronics and skincare product combinations plus user constraints "
            "against deterministic compatibility, conflict, and missing-accessory rules (< 0.1 ms)."
        ),
        annotations=ToolAnnotations(
            title="Check Product Compatibility & Conflicts",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        structured_output=True,
    )
    def tool_check_compatibility(
        texts: list[str],
        locale: str = "en",
        user_constraints: list[str] | None = None,
    ) -> dict[str, Any]:
        from bazaar_radar.normalizer.compatibility import check_compatibility

        findings = check_compatibility(
            texts,
            locale=locale,
            user_constraints=user_constraints or [],
        )
        return {
            "locale": locale,
            "finding_count": len(findings),
            "findings": [f.model_dump() for f in findings],
        }

    @mcp.tool(
        name="bazaar_audit_seo_geo",
        description=(
            "Run deterministic e-commerce SEO & GEO (AI Search Readiness) checks: "
            "AI crawler robots.txt governance, faceted URL bloat, product-page GEO score (0-100), "
            "and /llms.txt validation (< 0.5 ms, zero external LLM keys)."
        ),
        annotations=ToolAnnotations(
            title="Audit E-Commerce SEO & GEO Readiness",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        structured_output=True,
    )
    def tool_audit_seo_geo(
        robots_txt: str | None = None,
        urls: list[str] | None = None,
        page_html: str | None = None,
        product_highlights: list[str] | None = None,
        llms_txt: str | None = None,
        catalog_pages: list[dict[str, Any]] | None = None,
        locale: str = "en",
    ) -> dict[str, Any]:
        from bazaar_radar.seo import (
            CatalogPageInput,
            audit_faceted_urls,
            audit_oos_lifecycle,
            audit_robots_txt,
            detect_cannibalization,
            score_page_geo_readiness,
            validate_llms_txt,
        )

        result: dict[str, Any] = {}
        if robots_txt is not None:
            result["crawler_governance"] = audit_robots_txt(robots_txt).model_dump()
        if urls is not None:
            result["facet_audit"] = audit_faceted_urls(urls).model_dump()
        if page_html is not None:
            result["geo_readiness"] = score_page_geo_readiness(
                page_html, product_highlights=product_highlights or []
            ).model_dump()
        if llms_txt is not None:
            result["llms_txt_validation"] = validate_llms_txt(llms_txt).model_dump()
        if catalog_pages is not None:
            parsed_pages = [
                CatalogPageInput.model_validate(p, strict=False) for p in catalog_pages
            ]
            result["cannibalization"] = [
                c.model_dump() for c in detect_cannibalization(parsed_pages, locale=locale)
            ]
            result["oos_lifecycle"] = [
                f.model_dump() for f in audit_oos_lifecycle(parsed_pages)
            ]
        return result

    return mcp
