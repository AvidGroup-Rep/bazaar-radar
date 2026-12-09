"""Deterministic Counterfactual Regret ('buy now vs wait') analyzer."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from bazaar_radar.normalizer.locale_loader import load_locale

RegretVerdict = Literal[
    "buy_now",
    "wait_for_drop",
    "high_depletion_risk",
    "insufficient_history",
]

DiscountVerdict = Literal[
    "genuine_drop",
    "fake_anchor_markup",
    "inflated_strikethrough",
    "normal_market",
]


class FakeDiscountAssessment(BaseModel):
    """Deterministic 60-90d fake-discount & pre-sale anchor markup verdict."""

    model_config = ConfigDict(strict=True, frozen=True)

    verdict: DiscountVerdict
    advertised_discount_pct: float = Field(ge=0.0, le=1.0)
    real_savings_vs_median_pct: float
    is_fake_discount: bool
    reason: str


class TotalLandedCost(BaseModel):
    """Exact deterministic delivered cost (price + effective shipping + installment fee)."""

    model_config = ConfigDict(strict=True, frozen=True)

    item_price_minor: int = Field(ge=0)
    effective_shipping_minor: int = Field(ge=0)
    installment_fee_minor: int = Field(ge=0)
    total_landed_minor: int = Field(ge=0)
    currency: str
    hidden_overhead_ratio: float = Field(ge=0.0)


def detect_fake_discount(
    *,
    current_price: int,
    median_60d: int,
    min_60d: int,
    strikethrough_price: int | None = None,
    pre_sale_price_14d: int | None = None,
) -> FakeDiscountAssessment:
    """Detect pre-sale price inflation and fake strikethrough discounts (< 0.005 ms)."""
    if current_price <= 0 or median_60d <= 0 or min_60d <= 0:
        return FakeDiscountAssessment(
            verdict="normal_market",
            advertised_discount_pct=0.0,
            real_savings_vs_median_pct=0.0,
            is_fake_discount=False,
            reason="Insufficient positive price inputs.",
        )

    adv_pct = (
        round((strikethrough_price - current_price) / strikethrough_price, 4)
        if strikethrough_price is not None and strikethrough_price > current_price
        else 0.0
    )
    real_pct = round((median_60d - current_price) / median_60d, 4)
    strikethrough_inflated = (
        strikethrough_price is not None and strikethrough_price >= 1.15 * median_60d
    )
    pre_sale_spiked = pre_sale_price_14d is not None and pre_sale_price_14d >= 1.10 * median_60d

    if (pre_sale_spiked or strikethrough_inflated) and current_price >= 0.97 * median_60d:
        return FakeDiscountAssessment(
            verdict="fake_anchor_markup",
            advertised_discount_pct=adv_pct,
            real_savings_vs_median_pct=real_pct,
            is_fake_discount=True,
            reason=(
                f"Advertised discount ({adv_pct * 100:.0f}%) masks zero real drop vs "
                f"60d median ({median_60d})."
            ),
        )
    if strikethrough_inflated and current_price < 0.97 * median_60d:
        return FakeDiscountAssessment(
            verdict="inflated_strikethrough",
            advertised_discount_pct=adv_pct,
            real_savings_vs_median_pct=real_pct,
            is_fake_discount=True,
            reason=(
                f"Real drop is {real_pct * 100:.1f}%, but strikethrough anchor "
                f"({strikethrough_price}) is inflated above 60d median ({median_60d})."
            ),
        )
    if current_price <= min_60d * 1.03 or real_pct >= 0.08:
        return FakeDiscountAssessment(
            verdict="genuine_drop",
            advertised_discount_pct=adv_pct,
            real_savings_vs_median_pct=real_pct,
            is_fake_discount=False,
            reason=(
                f"Verified drop ({real_pct * 100:.1f}% below 60d median; "
                f"near 60d low {min_60d})."
            ),
        )
    return FakeDiscountAssessment(
        verdict="normal_market",
        advertised_discount_pct=adv_pct,
        real_savings_vs_median_pct=real_pct,
        is_fake_discount=False,
        reason="Price tracks normal 60d market band.",
    )


def calculate_total_landed_cost(
    *,
    item_price_minor: int,
    shipping_cost_minor: int = 0,
    free_shipping_min_minor: int | None = None,
    installment_fee_minor: int = 0,
    currency: str = "IRT",
) -> TotalLandedCost:
    """Compute exact deterministic delivered cost without speculative add-on guesses."""
    base = max(0, int(item_price_minor))
    if free_shipping_min_minor is not None and base >= free_shipping_min_minor:
        ship = 0
    else:
        ship = max(0, int(shipping_cost_minor))
    fee = max(0, int(installment_fee_minor))
    total = base + ship + fee
    overhead = round((ship + fee) / max(1, base), 4)
    return TotalLandedCost(
        item_price_minor=base,
        effective_shipping_minor=ship,
        installment_fee_minor=fee,
        total_landed_minor=total,
        currency=currency,
        hidden_overhead_ratio=overhead,
    )


class PriceHistorySummary(BaseModel):
    """Compact 30-day price distribution summary."""

    model_config = ConfigDict(strict=True, frozen=True)

    current_price: float = Field(gt=0.0)
    min_30d: float = Field(gt=0.0)
    median_30d: float = Field(gt=0.0)
    std_dev_30d: float = Field(ge=0.0)
    active_sellers_count: int = Field(ge=0)
    observations_count: int = Field(ge=0, default=10)


class RegretAssessment(BaseModel):
    """Deterministic counterfactual regret recommendation."""

    model_config = ConfigDict(strict=True, frozen=True)

    buy_now_score: float = Field(ge=0.0, le=1.0)
    verdict: RegretVerdict
    expected_savings_ratio: float = Field(ge=0.0, le=1.0)
    explanation: str


class RegretAnalyzer:
    """Computes deterministic buy_now_score in [0, 1] and localized verdict."""

    def __init__(self, *, min_observations: int = 5) -> None:
        self._min_observations = min_observations

    def assess(
        self,
        summary: PriceHistorySummary,
        *,
        locale: str = "en",
        locales_dir: Path | None = None,
    ) -> RegretAssessment:
        pack = load_locale(locale, locales_dir)
        msgs = pack.messages

        if summary.observations_count < self._min_observations:
            return RegretAssessment(
                buy_now_score=0.5,
                verdict="insufficient_history",
                expected_savings_ratio=0.0,
                explanation=msgs["verdict_insufficient_history"],
            )

        # Price position relative to 30-day median and min
        premium_vs_median = (summary.current_price - summary.median_30d) / summary.median_30d
        raw_savings = (summary.current_price - summary.min_30d) / summary.current_price
        expected_savings = max(0.0, min(1.0, raw_savings))

        # High depletion risk when <= 2 active sellers remain
        if summary.active_sellers_count <= 2 and premium_vs_median <= 0.15:
            score = max(0.70, min(0.95, 0.85 - max(0.0, premium_vs_median)))
            return RegretAssessment(
                buy_now_score=round(score, 4),
                verdict="high_depletion_risk",
                expected_savings_ratio=round(expected_savings, 4),
                explanation=msgs["verdict_high_depletion_risk"],
            )

        # Volatility dampener: higher volatility increases wait value if currently above median
        volatility_ratio = (
            summary.std_dev_30d / summary.median_30d if summary.median_30d > 0 else 0.0
        )
        vol_penalty = 0.35 * volatility_ratio if premium_vs_median > 0 else 0.0
        raw_score = 0.65 - (premium_vs_median * 2.2) - vol_penalty
        if summary.current_price <= summary.min_30d * 1.03:
            raw_score = max(raw_score, 0.88)

        score = max(0.0, min(1.0, raw_score))
        if score >= 0.60:
            verdict: RegretVerdict = "buy_now"
            explanation = msgs["verdict_buy_now"]
        else:
            verdict = "wait_for_drop"
            explanation = msgs["verdict_wait_for_drop"]

        return RegretAssessment(
            buy_now_score=round(score, 4),
            verdict=verdict,
            expected_savings_ratio=round(expected_savings, 4),
            explanation=explanation,
        )


# Re-export deterministic unit-price & shrinkflation helpers for direct analyzer imports
from bazaar_radar.regret.unit_price import (  # noqa: E402, F401
    compute_unit_price,
    detect_shrinkflation,
    extract_net_quantity,
)
