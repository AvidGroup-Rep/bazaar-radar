"""Unit tests for O(1) Beta-Binomial seller trust with 45-day exponential decay."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from bazaar_radar.memory.bayesian_trust import (
    PRIOR_ALPHA,
    PRIOR_BETA,
    update_seller_trust,
)


def test_bayesian_trust_asymmetric_penalties_and_decay() -> None:
    t0 = datetime(2026, 6, 1, 12, 0, tzinfo=UTC)

    # First verified match: alpha=3.0, beta=2.0 -> 0.60
    s1 = update_seller_trust(None, seller_key="seller-a", matched=True, observed_at=t0)
    assert s1.alpha_verified == pytest.approx(3.0)
    assert s1.beta_mismatch == pytest.approx(2.0)
    assert s1.truth_score == pytest.approx(0.6)

    # Mismatch penalizes harder (w_mismatch = 2.5): alpha=3.0, beta=4.5 -> 0.40
    s2 = update_seller_trust(s1, seller_key="seller-a", matched=False, observed_at=t0)
    assert s2.alpha_verified == pytest.approx(3.0)
    assert s2.beta_mismatch == pytest.approx(4.5)
    assert s2.truth_score == pytest.approx(0.4)

    # After 45 days (1 half-life), lambda=0.5: max(2.0, 1.5)=2.0, max(2.0, 2.25)=2.25
    t_half = t0 + timedelta(days=45)
    s3 = update_seller_trust(s2, seller_key="seller-a", matched=True, observed_at=t_half)
    assert s3.alpha_verified == pytest.approx(3.0)
    assert s3.beta_mismatch == pytest.approx(2.25)
    assert s3.total_checks == 3


def test_bayesian_trust_never_decays_below_prior() -> None:
    t0 = datetime(2026, 1, 1, 0, 0, tzinfo=UTC)
    s1 = update_seller_trust(None, seller_key="seller-b", matched=True, observed_at=t0)
    s2 = update_seller_trust(
        s1, seller_key="seller-b", matched=True, observed_at=t0 + timedelta(days=3650)
    )
    assert s2.alpha_verified >= PRIOR_ALPHA
    assert s2.beta_mismatch >= PRIOR_BETA
