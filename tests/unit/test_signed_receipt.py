"""Unit tests for Ed25519 PROV-O signed decision receipts and TruthVerifier."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from pydantic import HttpUrl

from bazaar_radar.evidence.prov_receipt import (
    generate_ed25519_keypair,
    sign_decision_receipt,
    verify_decision_receipt,
)
from bazaar_radar.evidence.truth_verifier import TruthVerifier
from bazaar_radar.models import EvidenceClaim, NormalizedMoney


def test_signed_receipt_roundtrip_and_tamper_detection() -> None:
    priv_b64, pub_b64 = generate_ed25519_keypair()
    now = datetime(2026, 6, 1, 12, 0, tzinfo=UTC)
    claim = EvidenceClaim(
        claim_key="wattage_w",
        claim_label_i18n={"en": "65W USB-C PD", "fa": "۶۵ وات تایپ سی"},
        status="verified_by_manufacturer",
        source_uri=HttpUrl("https://manufacturer.example/spec/65w"),
        observed_at=now,
        expires_at=now + timedelta(hours=24),
        confidence=0.99,
    )
    receipt = sign_decision_receipt(
        receipt_id="rcpt-001",
        locale="fa",
        seller_key="seller-tehran-1",
        variant_id="gan-65w-black",
        price=NormalizedMoney(
            amount_minor=1_450_000,
            currency="IRT",
            original_text="1,450,000 تومان",
            confidence=0.98,
        ),
        claims=[claim],
        why_not=["No bundled USB-C cable included"],
        commercial_disclosure={"sponsored": False, "affiliate_disclosure": "none"},
        checked_at=now,
        private_key_b64=priv_b64,
    )

    assert verify_decision_receipt(receipt, pub_b64) is True

    # Tampering with price must invalidate the Ed25519 signature
    tampered = receipt.model_copy(
        update={
            "price": receipt.price.model_copy(update={"amount_minor": 1_000_000}),
        }
    )
    assert verify_decision_receipt(tampered, pub_b64) is False


def test_truth_verifier_flags_stale_and_conflicting_claims() -> None:
    now = datetime(2026, 6, 1, 12, 0, tzinfo=UTC)
    claims = [
        EvidenceClaim(
            claim_key="warranty",
            claim_label_i18n={"en": "18 months"},
            status="seller_claimed",
            observed_at=now - timedelta(days=5),
            expires_at=now - timedelta(hours=1),
            confidence=0.8,
        ),
        EvidenceClaim(
            claim_key="wattage_w",
            claim_label_i18n={"en": "65W"},
            status="verified_by_manufacturer",
            observed_at=now,
            expires_at=now + timedelta(hours=24),
            confidence=0.98,
        ),
        EvidenceClaim(
            claim_key="wattage_w",
            claim_label_i18n={"en": "100W"},
            status="seller_claimed",
            observed_at=now,
            expires_at=now + timedelta(hours=24),
            confidence=0.6,
        ),
    ]
    report = TruthVerifier().reconcile(claims, now=now)
    assert "warranty" in report.stale_claim_keys
    assert "wattage_w" in report.conflicting_claim_keys
    assert report.verified_ratio == 0.0
