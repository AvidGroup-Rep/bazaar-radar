"""Merchant feed linter with 10x outlier, spec completeness, TTL & JIT destination checks."""

from __future__ import annotations

from bazaar_radar.linter.acp_rules import export_acp_feed_record, lint_acp_item
from bazaar_radar.linter.destination_check import check_destination_truth, extract_jsonld_offers
from bazaar_radar.linter.models import (
    FeedItemInput,
    LintIssue,
    LintReport,
    SingleOfferGateVerdict,
)
from bazaar_radar.linter.rules import (
    DomainDriftStatus,
    DomainLayoutDriftGuard,
    compute_adaptive_recrawl_hours,
    lint_feed,
    lint_single_offer,
)

__all__ = [
    "DomainDriftStatus",
    "DomainLayoutDriftGuard",
    "FeedItemInput",
    "LintIssue",
    "LintReport",
    "SingleOfferGateVerdict",
    "check_destination_truth",
    "compute_adaptive_recrawl_hours",
    "export_acp_feed_record",
    "extract_jsonld_offers",
    "lint_acp_item",
    "lint_feed",
    "lint_single_offer",
]
