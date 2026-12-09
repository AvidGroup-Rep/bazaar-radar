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
from bazaar_radar.regret.unit_price import (
    ParsedQuantity,
    ShrinkflationVerdict,
    UnitPriceMetrics,
    compute_unit_price,
    detect_shrinkflation,
    extract_net_quantity,
)

__all__ = [
    "DiscountVerdict",
    "FakeDiscountAssessment",
    "LiveOfferSnapshot",
    "ParsedQuantity",
    "PriceHistorySummary",
    "PurchaseSnapshot",
    "RegretAnalyzer",
    "RegretAssessment",
    "RegretVerdict",
    "ShadowAlertEvent",
    "ShadowGuard",
    "ShrinkflationVerdict",
    "TotalLandedCost",
    "UnitPriceMetrics",
    "calculate_total_landed_cost",
    "compute_unit_price",
    "detect_fake_discount",
    "detect_shrinkflation",
    "extract_net_quantity",
]
