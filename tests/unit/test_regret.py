"""Unit tests for deterministic Counterfactual Regret Analyzer and Shadow Guard."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from bazaar_radar.regret.analyzer import PriceHistorySummary, RegretAnalyzer
from bazaar_radar.regret.shadow_guard import LiveOfferSnapshot, PurchaseSnapshot, ShadowGuard


def test_regret_analyzer_verdicts_en_and_fa() -> None:
    analyzer = RegretAnalyzer()

    buy_now = analyzer.assess(
        PriceHistorySummary(
            current_price=1_000_000,
            min_30d=990_000,
            median_30d=1_200_000,
            std_dev_30d=80_000,
            active_sellers_count=8,
            observations_count=20,
        ),
        locale="fa",
    )
    assert buy_now.verdict == "buy_now"
    assert buy_now.buy_now_score >= 0.85

    wait = analyzer.assess(
        PriceHistorySummary(
            current_price=140.0,
            min_30d=95.0,
            median_30d=105.0,
            std_dev_30d=15.0,
            active_sellers_count=12,
            observations_count=20,
        ),
        locale="en",
    )
    assert wait.verdict == "wait_for_drop"
    assert wait.buy_now_score < 0.60

    depletion = analyzer.assess(
        PriceHistorySummary(
            current_price=105.0,
            min_30d=98.0,
            median_30d=100.0,
            std_dev_30d=5.0,
            active_sellers_count=2,
            observations_count=15,
        ),
        locale="en",
    )
    assert depletion.verdict == "high_depletion_risk"

    insufficient = analyzer.assess(
        PriceHistorySummary(
            current_price=100.0,
            min_30d=100.0,
            median_30d=100.0,
            std_dev_30d=0.0,
            active_sellers_count=5,
            observations_count=2,
        ),
        locale="en",
    )
    assert insufficient.verdict == "insufficient_history"


def test_shadow_guard_alerts_on_7pct_drop_and_respects_window() -> None:
    t0 = datetime(2026, 6, 1, 10, 0, tzinfo=UTC)
    purchase = PurchaseSnapshot(
        purchase_id="p-1",
        seller_key="s-orig",
        variant_id="v-65w",
        paid_price=100.0,
        seller_truth_score=0.70,
        purchased_at=t0,
        window_hours=48,
    )
    offer = LiveOfferSnapshot(
        seller_key="s-better",
        variant_id="v-65w",
        live_price=90.0,
        seller_truth_score=0.92,
        observed_at=t0 + timedelta(hours=12),
    )

    guard = ShadowGuard()
    alert = guard.evaluate(purchase, [offer], now=t0 + timedelta(hours=12))
    assert alert is not None
    assert alert.reason == "both"
    assert alert.savings_ratio == 0.10

    # After 48h return window expires, no alert is emitted
    expired = guard.evaluate(purchase, [offer], now=t0 + timedelta(hours=60))
    assert expired is None
