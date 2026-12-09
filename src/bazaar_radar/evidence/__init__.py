"""Evidence verification, fail-closed SSRF guard, anti-slop, review rings, and PROV-O receipts."""

from __future__ import annotations

from bazaar_radar.evidence.anti_slop import (
    AntiSlopClusterResult,
    AntiSlopEngine,
    DocumentInput,
    ReviewPrefilterResult,
    compute_simhash_64,
    hamming_distance,
    score_review_experience_density,
)
from bazaar_radar.evidence.authenticity import (
    AuthenticityAssessment,
    AuthenticitySignal,
    assess_offer_authenticity,
)
from bazaar_radar.evidence.fetcher import FetchedDocument, SafeFetcher
from bazaar_radar.evidence.prov_receipt import (
    canonical_json_bytes,
    create_purchase_mandate_draft,
    generate_ed25519_keypair,
    sign_decision_receipt,
    verify_decision_receipt,
    verify_purchase_mandate_draft,
)
from bazaar_radar.evidence.review_ring import ReviewInput, ReviewRingDetector, ReviewRingReport
from bazaar_radar.evidence.ssrf_guard import SSRFGuard
from bazaar_radar.evidence.truth_verifier import (
    ClaimVerificationReport,
    OfferCandidate,
    RankedOffer,
    TruthVerifier,
    rank_offers,
)

__all__ = [
    "AntiSlopClusterResult",
    "AntiSlopEngine",
    "AuthenticityAssessment",
    "AuthenticitySignal",
    "ClaimVerificationReport",
    "DocumentInput",
    "FetchedDocument",
    "OfferCandidate",
    "RankedOffer",
    "ReviewInput",
    "ReviewPrefilterResult",
    "ReviewRingDetector",
    "ReviewRingReport",
    "SSRFGuard",
    "SafeFetcher",
    "TruthVerifier",
    "assess_offer_authenticity",
    "canonical_json_bytes",
    "compute_simhash_64",
    "create_purchase_mandate_draft",
    "generate_ed25519_keypair",
    "hamming_distance",
    "rank_offers",
    "score_review_experience_density",
    "sign_decision_receipt",
    "verify_decision_receipt",
    "verify_purchase_mandate_draft",
]
