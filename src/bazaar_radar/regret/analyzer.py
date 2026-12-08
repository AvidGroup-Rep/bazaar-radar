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
