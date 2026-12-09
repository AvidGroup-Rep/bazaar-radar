"""Merchant feed linter with 10x outlier, spec completeness, TTL & JIT destination checks."""

from __future__ import annotations

from bazaar_radar.linter.destination_check import check_destination_truth, extract_jsonld_offers
from bazaar_radar.linter.models import (
    FeedItemInput,
    LintIssue,
    LintReport,
    SingleOfferGateVerdict,
)
from bazaar_radar.linter.rules import lint_feed, lint_single_offer

__all__ = [
    "FeedItemInput",
    "LintIssue",
    "LintReport",
    "SingleOfferGateVerdict",
    "check_destination_truth",
    "extract_jsonld_offers",
    "lint_feed",
    "lint_single_offer",
]
