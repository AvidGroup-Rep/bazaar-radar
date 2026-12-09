"""Multi-source evidence reconciliation, freshness TTL checks, and zero-bias offer ranker."""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Sequence
from datetime import UTC, datetime

from pydantic import BaseModel, ConfigDict, Field

from bazaar_radar.models import EvidenceClaim


class ClaimVerificationReport(BaseModel):
    """Result of reconciling multiple EvidenceClaims and checking freshness TTLs."""

    model_config = ConfigDict(strict=True, frozen=True)

    reconciled_claims: list[EvidenceClaim]
    stale_claim_keys: list[str]
    conflicting_claim_keys: list[str]
    verified_ratio: float = Field(ge=0.0, le=1.0)


class OfferCandidate(BaseModel):
    """Candidate offer scored deterministically with strict zero-bias commercial isolation."""

    model_config = ConfigDict(strict=True, frozen=True)

    seller_key: str = Field(min_length=1)
    variant_id: str = Field(min_length=1)
    truth_score: float = Field(ge=0.0, le=1.0)
    spec_match_ratio: float = Field(ge=0.0, le=1.0)
    observed_at: datetime
    # Commercial flags are preserved for disclosure ONLY and MUST NEVER influence rank score
    is_affiliated_marketplace: bool = False
    sponsored: bool = False


class RankedOffer(BaseModel):
    """Deterministic zero-bias ranked offer output."""

    model_config = ConfigDict(strict=True, frozen=True)

    seller_key: str
    variant_id: str
    rank_score: float = Field(ge=0.0, le=1.0)
    freshness_score: float = Field(ge=0.0, le=1.0)
    truth_score: float = Field(ge=0.0, le=1.0)
    spec_match_ratio: float = Field(ge=0.0, le=1.0)
    is_affiliated_marketplace: bool
    sponsored: bool


def rank_offers(
    offers: Sequence[OfferCandidate],
    *,
    now: datetime | None = None,
    freshness_half_life_hours: float = 24.0,
) -> list[RankedOffer]:
    """Deterministically rank offers by truth (50%), freshness (25%), and spec match (25%).

    Commercial metadata (`is_affiliated_marketplace`, `sponsored`) is intentionally excluded
    from every score and tie-breaker to satisfy the Zero-Bias Ranking Invariant.
    """
    check_now = now or datetime.now(UTC)
    ranked: list[RankedOffer] = []
    for offer in offers:
        obs = (
            offer.observed_at
            if offer.observed_at.tzinfo is not None
            else offer.observed_at.replace(tzinfo=UTC)
        )
        age_hours = max(0.0, (check_now - obs).total_seconds() / 3600.0)
        freshness = math.pow(0.5, age_hours / freshness_half_life_hours)
        score = (
            0.50 * offer.truth_score
            + 0.25 * freshness
            + 0.25 * offer.spec_match_ratio
        )
        ranked.append(
            RankedOffer(
                seller_key=offer.seller_key,
                variant_id=offer.variant_id,
                rank_score=round(min(1.0, max(0.0, score)), 6),
                freshness_score=round(min(1.0, max(0.0, freshness)), 6),
                truth_score=offer.truth_score,
                spec_match_ratio=offer.spec_match_ratio,
                is_affiliated_marketplace=offer.is_affiliated_marketplace,
                sponsored=offer.sponsored,
            )
        )

    ranked.sort(key=lambda r: (-r.rank_score, r.seller_key, r.variant_id))
    return ranked


class TruthVerifier:
    """Reconciles claims across sources, detects conflicts, and enforces expires_at freshness."""

    def reconcile(
        self,
        claims: list[EvidenceClaim],
        *,
        now: datetime | None = None,
    ) -> ClaimVerificationReport:
        check_time = now or datetime.now(UTC)
        if not claims:
            return ClaimVerificationReport(
                reconciled_claims=[],
                stale_claim_keys=[],
                conflicting_claim_keys=[],
                verified_ratio=0.0,
            )

        grouped: dict[str, list[EvidenceClaim]] = defaultdict(list)
        for claim in claims:
            grouped[claim.claim_key].append(claim)

        reconciled: list[EvidenceClaim] = []
        stale_keys: list[str] = []
        conflicting_keys: list[str] = []

        for claim_key, group in grouped.items():
            # Mark stale if all observations for this claim are expired
            fresh_group = [
                c for c in group if c.expires_at is None or c.expires_at >= check_time
            ]
            if not fresh_group:
                stale_keys.append(claim_key)
                latest = max(group, key=lambda c: c.observed_at)
                reconciled.append(
                    latest.model_copy(update={"status": "unknown", "confidence": 0.0})
                )
                continue

            statuses = {c.status for c in fresh_group}
            # Conflict if manufacturer-verified disagrees with seller-claimed or explicit conflict
            has_conflict = "conflicting" in statuses or (
                len(statuses) > 1
                and "verified_by_manufacturer" in statuses
                and "seller_claimed" in statuses
                and len({tuple(sorted(c.claim_label_i18n.items())) for c in fresh_group}) > 1
            )
            if has_conflict:
                conflicting_keys.append(claim_key)
                latest = max(fresh_group, key=lambda c: c.observed_at)
                reconciled.append(
                    latest.model_copy(
                        update={
                            "status": "conflicting",
                            "confidence": min(latest.confidence, 0.35),
                        }
                    )
                )
                continue

            # Prefer highest-trust status: verified_by_manufacturer > geo_verified > seller_claimed
            rank = {
                "verified_by_manufacturer": 3,
                "geo_verified": 2,
                "seller_claimed": 1,
                "unknown": 0,
                "conflicting": 0,
            }
            best = max(fresh_group, key=lambda c: (rank[c.status], c.confidence, c.observed_at))
            reconciled.append(best)

        verified_count = sum(
            1 for c in reconciled if c.status in {"verified_by_manufacturer", "geo_verified"}
        )
        ratio = verified_count / len(reconciled) if reconciled else 0.0

        return ClaimVerificationReport(
            reconciled_claims=reconciled,
            stale_claim_keys=sorted(stale_keys),
            conflicting_claim_keys=sorted(conflicting_keys),
            verified_ratio=round(ratio, 4),
        )


# Re-export deterministic counterfeit & physical-sanity guard alongside TruthVerifier
from bazaar_radar.evidence.authenticity import (  # noqa: E402, F401
    AuthenticityAssessment,
    AuthenticitySignal,
    assess_offer_authenticity,
)
