"""Deterministic Counterfactual Regret analysis and post-purchase Shadow Guard."""

from __future__ import annotations

from bazaar_radar.regret.analyzer import (
    DiscountVerdict,
    FakeDiscountAssessment,
    PriceHistorySummary,
    RegretAnalyzer,
    RegretAssessment,
    RegretVerdict,
    TotalLandedCost,
    calculate_total_landed_cost,
    detect_fake_discount,
)
from bazaar_radar.regret.shadow_guard import (
    LiveOfferSnapshot,
    PurchaseSnapshot,
    ShadowAlertEvent,
    ShadowGuard,
)

__all__ = [
    "DiscountVerdict",
    "FakeDiscountAssessment",
    "LiveOfferSnapshot",
    "PriceHistorySummary",
    "PurchaseSnapshot",
    "RegretAnalyzer",
    "RegretAssessment",
    "RegretVerdict",
    "ShadowAlertEvent",
    "ShadowGuard",
    "TotalLandedCost",
    "calculate_total_landed_cost",
    "detect_fake_discount",
]
