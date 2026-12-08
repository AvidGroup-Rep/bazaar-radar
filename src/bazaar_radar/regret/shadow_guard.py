"""Post-purchase Shadow Guard evaluating price drops (>= 7%) & higher-truth matches."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

AlertReason = Literal["price_drop", "higher_truth_match", "both"]


class PurchaseSnapshot(BaseModel):
    """Consented post-purchase record tracked during the return/cancellation window."""

    model_config = ConfigDict(strict=True, frozen=True)

    purchase_id: str = Field(min_length=1)
    seller_key: str = Field(min_length=1)
    variant_id: str = Field(min_length=1)
    paid_price: float = Field(gt=0.0)
    seller_truth_score: float = Field(ge=0.0, le=1.0)
    purchased_at: datetime
    window_hours: int = Field(default=48, ge=1, le=720)


class LiveOfferSnapshot(BaseModel):
    """Competing or updated live offer observed during the return window."""

    model_config = ConfigDict(strict=True, frozen=True)

    seller_key: str = Field(min_length=1)
    variant_id: str = Field(min_length=1)
    live_price: float = Field(gt=0.0)
    seller_truth_score: float = Field(ge=0.0, le=1.0)
    observed_at: datetime


class ShadowAlertEvent(BaseModel):
    """Actionable alert emitted when a significantly better offer appears within window_hours."""

    model_config = ConfigDict(strict=True, frozen=True)

    purchase_id: str
    better_seller_key: str
    reason: AlertReason
    savings_amount: float = Field(ge=0.0)
    savings_ratio: float = Field(ge=0.0, le=1.0)
    truth_score_gain: float


class ShadowGuard:
    """Evaluates live offers within the user's return/cancellation window."""

    def __init__(
        self,
        *,
        min_drop_ratio: float = 0.07,
        min_truth_gain: float = 0.15,
    ) -> None:
        self._min_drop_ratio = min_drop_ratio
        self._min_truth_gain = min_truth_gain

    def evaluate(
        self,
        purchase: PurchaseSnapshot,
        live_offers: list[LiveOfferSnapshot],
        *,
        now: datetime | None = None,
    ) -> ShadowAlertEvent | None:
        """Return the strongest ShadowAlertEvent if within window_hours, else None."""
        check_now = now or datetime.now(UTC)
        deadline = purchase.purchased_at + timedelta(hours=purchase.window_hours)
        if check_now > deadline:
            return None

        best_alert: ShadowAlertEvent | None = None
        for offer in live_offers:
            if offer.variant_id != purchase.variant_id:
                continue
            savings = max(0.0, purchase.paid_price - offer.live_price)
            savings_ratio = savings / purchase.paid_price if purchase.paid_price > 0 else 0.0
            truth_gain = offer.seller_truth_score - purchase.seller_truth_score

            is_drop = savings_ratio >= self._min_drop_ratio
            is_higher_truth = (
                truth_gain >= self._min_truth_gain and offer.live_price <= purchase.paid_price
            )

            if not (is_drop or is_higher_truth):
                continue

            reason: AlertReason = (
                "both"
                if (is_drop and is_higher_truth)
                else ("price_drop" if is_drop else "higher_truth_match")
            )
            candidate = ShadowAlertEvent(
                purchase_id=purchase.purchase_id,
                better_seller_key=offer.seller_key,
                reason=reason,
                savings_amount=round(savings, 2),
                savings_ratio=round(savings_ratio, 4),
                truth_score_gain=round(truth_gain, 4),
            )
            if best_alert is None or (
                candidate.savings_ratio,
                candidate.truth_score_gain,
            ) > (best_alert.savings_ratio, best_alert.truth_score_gain):
                best_alert = candidate

        return best_alert
