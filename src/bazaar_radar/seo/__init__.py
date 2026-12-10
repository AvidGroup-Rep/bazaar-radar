"""Deterministic E-Commerce SEO & GEO (AI Search Readiness) toolkit (< 0.5 ms)."""

from __future__ import annotations

from bazaar_radar.seo.crawler_governance import (
    TRACKED_BOTS,
    CrawlerAccessStatus,
    CrawlerGovernanceReport,
    audit_robots_txt,
    recommend_robots_policy,
)
from bazaar_radar.seo.geo_and_llms import (
    GeoReadinessReport,
    LlmsTxtValidationReport,
    check_llms_txt_links,
    generate_llms_txt,
    score_page_geo_readiness,
    validate_llms_txt,
)
from bazaar_radar.seo.url_and_oos import (
    CannibalizationCluster,
    CatalogPageInput,
    FacetAuditReport,
    FacetUrlFinding,
    OosLifecycleFinding,
    audit_faceted_urls,
    audit_oos_lifecycle,
    detect_cannibalization,
)

__all__ = [
    "TRACKED_BOTS",
    "CannibalizationCluster",
    "CatalogPageInput",
    "CrawlerAccessStatus",
    "CrawlerGovernanceReport",
    "FacetAuditReport",
    "FacetUrlFinding",
    "GeoReadinessReport",
    "LlmsTxtValidationReport",
    "OosLifecycleFinding",
    "audit_faceted_urls",
    "audit_oos_lifecycle",
    "audit_robots_txt",
    "check_llms_txt_links",
    "detect_cannibalization",
    "generate_llms_txt",
    "recommend_robots_policy",
    "score_page_geo_readiness",
    "validate_llms_txt",
]
