"""Deterministic O(1) Beta-Binomial seller trust with exponential decay (H = 45 days)."""

from __future__ import annotations

from datetime import UTC, datetime

from pydantic import BaseModel, ConfigDict, Field

HALF_LIFE_DAYS = 45.0
PRIOR_ALPHA = 2.0
PRIOR_BETA = 2.0
MATCH_WEIGHT = 1.0
MISMATCH_WEIGHT = 2.5


class SellerTrustState(BaseModel):
    """O(1) Bayesian Beta-Binomial parameters for a single seller."""

    model_config = ConfigDict(strict=True, frozen=True)

    seller_key: str = Field(min_length=1)
    alpha_verified: float = Field(ge=PRIOR_ALPHA, default=PRIOR_ALPHA)
    beta_mismatch: float = Field(ge=PRIOR_BETA, default=PRIOR_BETA)
    total_checks: int = Field(ge=0, default=0)
    last_consolidated_at: datetime

    @property
    def truth_score(self) -> float:
        return compute_truth_score(self.alpha_verified, self.beta_mismatch)


def compute_truth_score(alpha_verified: float, beta_mismatch: float) -> float:
    """Return posterior mean TruthScore = alpha / (alpha + beta)."""
    denom = alpha_verified + beta_mismatch
    return alpha_verified / denom if denom > 0 else 0.5


def update_seller_trust(
    current: SellerTrustState | None,
    *,
    seller_key: str,
    matched: bool,
    observed_at: datetime | None = None,
    half_life_days: float = HALF_LIFE_DAYS,
) -> SellerTrustState:
    """Apply exponential decay and asymmetric Beta-Binomial update in O(1)."""
    now = observed_at or datetime.now(UTC)
    if current is None:
        alpha_decayed = PRIOR_ALPHA
        beta_decayed = PRIOR_BETA
        total_checks = 0
    else:
        delta_days = max(0.0, (now - current.last_consolidated_at).total_seconds() / 86400.0)
        decay = 2.0 ** (-delta_days / half_life_days)
        alpha_decayed = max(PRIOR_ALPHA, decay * current.alpha_verified)
        beta_decayed = max(PRIOR_BETA, decay * current.beta_mismatch)
        total_checks = current.total_checks

    alpha_new = alpha_decayed + (MATCH_WEIGHT if matched else 0.0)
    beta_new = beta_decayed + (0.0 if matched else MISMATCH_WEIGHT)
    return SellerTrustState(
        seller_key=seller_key,
        alpha_verified=alpha_new,
        beta_mismatch=beta_new,
        total_checks=total_checks + 1,
        last_consolidated_at=now,
    )
