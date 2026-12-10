"""Faceted URL bloat guard, entity-based cannibalization detector, and OOS SEO lifecycle guard."""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Sequence
from typing import Literal
from urllib.parse import parse_qs, urlparse

from pydantic import BaseModel, ConfigDict, Field

from bazaar_radar.normalizer.engine import normalize_text
from bazaar_radar.normalizer.entity_matcher import extract_entity_signature

_CANNIBAL_TOKEN_RE = re.compile(r"[a-z0-9\u0600-\u06ff]+")
_PROMO_STOPWORDS: frozenset[str] = frozenset(
    {"تخفیف", "ویژه", "خرید", "قیمت", "ارزان", "فروش", "sale", "promo", "offer", "buy", "cheap"}
)

_CRAWL_TRAP_PARAMS: frozenset[str] = frozenset(
    {
        "sort",
        "orderby",
        "order",
        "dir",
        "view",
        "limit",
        "per_page",
        "sessionid",
        "sid",
        "phpsessid",
        "utm_source",
        "utm_medium",
        "utm_campaign",
        "utm_term",
        "utm_content",
        "fbclid",
        "gclid",
        "ref",
    }
)

_FILTER_PARAMS: frozenset[str] = frozenset(
    {
        "color",
        "colour",
        "size",
        "brand",
        "price",
        "min_price",
        "max_price",
        "material",
        "rating",
        "stock",
        "in_stock",
        "filter",
        "attr",
        "tag",
    }
)


class FacetUrlFinding(BaseModel):
    """Single faceted navigation or index-bloat finding on a storefront URL."""

    model_config = ConfigDict(strict=True, frozen=True)

    url: str
    code: str
    severity: Literal["error", "warning"]
    recommendation: str


class FacetAuditReport(BaseModel):
    """Aggregated faceted navigation crawl-budget audit."""

    model_config = ConfigDict(strict=True, frozen=True)

    total_urls: int
    flagged_urls: int
    findings: list[FacetUrlFinding] = Field(default_factory=list)


class CatalogPageInput(BaseModel):
    """Minimal catalog page descriptor for cannibalization or OOS audits."""

    model_config = ConfigDict(strict=True, frozen=True)

    url: str = Field(min_length=1)
    title: str = Field(min_length=1)
    category: str = "general"
    brand: str | None = None
    gtin: str | None = None
    in_stock: bool = True
    http_status: int = 200
    schema_availability: str | None = None
    has_backlinks: bool = False
    redirect_target: str | None = None
    has_similar_alternatives: bool = False
    canonical_url: str | None = None
    has_noindex: bool = False


class CannibalizationCluster(BaseModel):
    """Group of competing storefront URLs targeting the exact same canonical entity."""

    model_config = ConfigDict(strict=True, frozen=True)

    canonical_fingerprint: str
    competing_urls: list[str]
    suggested_canonical: str
    recommendation: str


class OosLifecycleFinding(BaseModel):
    """SEO equity risk finding for an out-of-stock or discontinued product page."""

    model_config = ConfigDict(strict=True, frozen=True)

    url: str
    code: str
    severity: Literal["error", "warning"]
    recommendation: str


def audit_faceted_urls(
    urls: Sequence[str],
    *,
    max_indexable_filters: int = 2,
) -> FacetAuditReport:
    """Detect crawl-trap parameters and multi-filter index bloat (< 0.05 ms per URL)."""
    findings: list[FacetUrlFinding] = []
    flagged: set[str] = set()

    for url in urls:
        parsed = urlparse(url)
        qs = parse_qs(parsed.query, keep_blank_values=True)
        if not qs:
            continue
        keys_lower = {k.lower() for k in qs}

        traps = sorted(keys_lower & _CRAWL_TRAP_PARAMS)
        if traps:
            flagged.add(url)
            findings.append(
                FacetUrlFinding(
                    url=url,
                    code="CRAWL_TRAP_PARAMETER",
                    severity="warning",
                    recommendation=(
                        f"Strip or canonicalize non-indexable parameter(s) {', '.join(traps)} "
                        "to prevent crawl-budget waste."
                    ),
                )
            )

        filter_hits = sorted(keys_lower & _FILTER_PARAMS)
        if len(filter_hits) > max_indexable_filters:
            flagged.add(url)
            findings.append(
                FacetUrlFinding(
                    url=url,
                    code="MULTI_FACET_INDEX_BLOAT",
                    severity="error",
                    recommendation=(
                        f"URL combines {len(filter_hits)} filter parameters "
                        f"({', '.join(filter_hits)}); apply canonical to parent category or "
                        "block via robots/noindex to avoid combinatorial index bloat."
                    ),
                )
            )

    return FacetAuditReport(
        total_urls=len(urls),
        flagged_urls=len(flagged),
        findings=findings,
    )


def _clean_title_tokens(title: str) -> set[str]:
    norm = normalize_text(title)
    return {t for t in _CANNIBAL_TOKEN_RE.findall(norm) if len(t) > 1 and t not in _PROMO_STOPWORDS}


def detect_cannibalization(
    pages: Sequence[CatalogPageInput],
    *,
    locale: str = "en",
    jaccard_threshold: float = 0.65,
) -> list[CannibalizationCluster]:
    """Detect competing URLs targeting the same product entity via Spec-Veto ER + token Jaccard."""
    # Group strictly by (category, brand, specs_key) so conflicting variants NEVER merge
    spec_buckets: dict[str, list[tuple[CatalogPageInput, str, set[str]]]] = defaultdict(list)
    for page in pages:
        if page.has_noindex:
            continue
        sig = extract_entity_signature(
            page.title,
            category=page.category,
            brand_hint=page.brand,
            locale=locale,
            gtin=page.gtin,
        )
        bucket_key = (
            f"gtin:{sig.gtin}" if sig.gtin else f"{sig.category}:{sig.brand}:{sig.specs_key}"
        )
        spec_buckets[bucket_key].append(
            (page, sig.canonical_fingerprint, _clean_title_tokens(page.title))
        )

    clusters: list[CannibalizationCluster] = []
    for _bkey, entries in spec_buckets.items():
        if len(entries) < 2:
            continue
        # Deterministic single-linkage clustering within the spec-compatible bucket
        groups: list[tuple[str, list[CatalogPageInput], set[str]]] = []
        for page, fp, toks in entries:
            placed = False
            for idx, (rep_fp, grp_pages, rep_toks) in enumerate(groups):
                same_fp = fp == rep_fp
                jacc = len(toks & rep_toks) / max(1, len(toks | rep_toks))
                if same_fp or jacc >= jaccard_threshold:
                    grp_pages.append(page)
                    groups[idx] = (rep_fp, grp_pages, rep_toks | toks)
                    placed = True
                    break
            if not placed:
                groups.append((fp, [page], set(toks)))

        for rep_fp, grp_pages, _ in groups:
            unique_urls = list(dict.fromkeys(p.url for p in grp_pages))
            if len(unique_urls) < 2:
                continue
            ranked = sorted(
                grp_pages,
                key=lambda p: (not p.in_stock, not p.has_backlinks, len(p.url), p.url),
            )
            master = ranked[0].url
            clusters.append(
                CannibalizationCluster(
                    canonical_fingerprint=rep_fp,
                    competing_urls=unique_urls,
                    suggested_canonical=master,
                    recommendation=(
                        f"Consolidate {len(unique_urls)} competing URLs for '{rep_fp}' by "
                        f"pointing rel=canonical (or 301 redirect) to {master}."
                    ),
                )
            )
    return clusters


def audit_oos_lifecycle(pages: Sequence[CatalogPageInput]) -> list[OosLifecycleFinding]:
    """Audit out-of-stock / discontinued pages for SEO equity loss and AI feed drift."""
    findings: list[OosLifecycleFinding] = []
    for page in pages:
        # 1. Canonical + noindex conflict on any page
        if page.has_noindex and page.canonical_url and page.canonical_url != page.url:
            findings.append(
                OosLifecycleFinding(
                    url=page.url,
                    code="CANONICAL_NOINDEX_CONFLICT",
                    severity="warning",
                    recommendation=(
                        "Do not combine noindex with a cross-page rel=canonical; pick one "
                        "signal so search engines consolidate equity cleanly."
                    ),
                )
            )

        if page.in_stock:
            continue

        # 2. Hard 404/410 on a page with backlink equity
        if page.http_status in {404, 410} and page.has_backlinks:
            findings.append(
                OosLifecycleFinding(
                    url=page.url,
                    code="OOS_HARD_404_EQUITY_LOSS",
                    severity="error",
                    recommendation=(
                        "High-authority out-of-stock URL returns 404/410 and discards backlinks; "
                        "keep live as OutOfStock with in-stock alternatives or 301 to closest SKU."
                    ),
                )
            )

        # 3. Generic 301 redirect to homepage or root category
        if page.http_status in {301, 302, 308} and page.redirect_target:
            target_path = urlparse(page.redirect_target).path.strip("/")
            if target_path == "" or target_path in {"shop", "products", "catalog"}:
                findings.append(
                    OosLifecycleFinding(
                        url=page.url,
                        code="OOS_GENERIC_REDIRECT_SOFT_404",
                        severity="warning",
                        recommendation=(
                            "Redirecting an out-of-stock SKU to homepage/generic shop triggers "
                            "soft-404 signals; redirect to exact successor or keep live."
                        ),
                    )
                )

        # 4. Schema availability claims InStock while feed says out of stock
        if page.schema_availability and "instock" in page.schema_availability.lower():
            findings.append(
                OosLifecycleFinding(
                    url=page.url,
                    code="OOS_SCHEMA_FEED_MISMATCH",
                    severity="error",
                    recommendation=(
                        "Page JSON-LD declares InStock while catalog feed is out_of_stock; "
                        "sync Offer.availability to OutOfStock to avoid AI/Merchant disapproval."
                    ),
                )
            )

        # 5. Live OOS page without in-stock similar alternatives
        if page.http_status == 200 and not page.has_similar_alternatives:
            findings.append(
                OosLifecycleFinding(
                    url=page.url,
                    code="OOS_MISSING_SIMILAR_ALTERNATIVES",
                    severity="warning",
                    recommendation=(
                        "Add in-stock replacement links (and schema.org isSimilarTo) on live "
                        "out-of-stock pages to retain shoppers and AI recommendations."
                    ),
                )
            )
    return findings
