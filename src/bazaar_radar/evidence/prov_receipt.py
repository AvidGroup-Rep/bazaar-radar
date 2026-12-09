"""W3C PROV-O Decision Receipt with RFC 8785 canonical JSON and Ed25519 sign/verify."""

from __future__ import annotations

import base64
import hashlib
import json
from datetime import UTC, datetime
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from bazaar_radar.models import (
    EvidenceClaim,
    NormalizedMoney,
    PurchaseMandateDraft,
    SignedDecisionReceipt,
)


def generate_ed25519_keypair() -> tuple[str, str]:
    """Generate a fresh Ed25519 keypair as base64 raw 32-byte (private_b64, public_b64)."""
    priv = Ed25519PrivateKey.generate()
    pub = priv.public_key()
    priv_b64 = base64.b64encode(priv.private_bytes_raw()).decode("ascii")
    pub_b64 = base64.b64encode(pub.public_bytes_raw()).decode("ascii")
    return priv_b64, pub_b64


def canonical_json_bytes(payload: dict[str, Any]) -> bytes:
    """Serialize a JSON-compatible mapping deterministically (RFC 8785 JCS-style UTF-8)."""
    return json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")


def _unsigned_receipt_dict(receipt: SignedDecisionReceipt) -> dict[str, Any]:
    data = receipt.model_dump(mode="json")
    data.pop("signature_b64", None)
    return data


def sign_decision_receipt(
    *,
    receipt_id: str,
    locale: str,
    seller_key: str,
    variant_id: str,
    price: NormalizedMoney,
    claims: list[EvidenceClaim],
    why_not: list[str],
    commercial_disclosure: dict[str, bool | str],
    checked_at: datetime,
    private_key_b64: str,
) -> SignedDecisionReceipt:
    """Create and Ed25519-sign a W3C PROV-O SignedDecisionReceipt."""
    priv_bytes = base64.b64decode(private_key_b64)
    private_key = Ed25519PrivateKey.from_private_bytes(priv_bytes)

    draft = SignedDecisionReceipt(
        receipt_id=receipt_id,
        locale=locale,
        seller_key=seller_key,
        variant_id=variant_id,
        price=price,
        claims=claims,
        why_not=why_not,
        commercial_disclosure=commercial_disclosure,
        checked_at=checked_at,
        signature_b64="pending",
    )
    canonical = canonical_json_bytes(_unsigned_receipt_dict(draft))
    sig_b64 = base64.b64encode(private_key.sign(canonical)).decode("ascii")
    return draft.model_copy(update={"signature_b64": sig_b64})


def verify_decision_receipt(receipt: SignedDecisionReceipt, public_key_b64: str) -> bool:
    """Verify the Ed25519 signature of a SignedDecisionReceipt."""
    try:
        pub_bytes = base64.b64decode(public_key_b64)
        public_key = Ed25519PublicKey.from_public_bytes(pub_bytes)
        sig_bytes = base64.b64decode(receipt.signature_b64)
        canonical = canonical_json_bytes(_unsigned_receipt_dict(receipt))
        public_key.verify(sig_bytes, canonical)
        return True
    except (InvalidSignature, ValueError):
        return False


def _unsigned_mandate_dict(mandate: PurchaseMandateDraft) -> dict[str, Any]:
    data = mandate.model_dump(mode="json")
    data.pop("signature_b64", None)
    return data


def create_purchase_mandate_draft(
    receipt: SignedDecisionReceipt,
    *,
    mandate_id: str,
    max_price: NormalizedMoney,
    expires_at: datetime,
    private_key_b64: str,
    requires_human_approval: bool = True,
) -> PurchaseMandateDraft:
    """Create and Ed25519-sign an AP2-ready PurchaseMandateDraft bound to a decision receipt."""
    if max_price.currency != receipt.price.currency:
        raise ValueError(
            f"Mandate currency '{max_price.currency}' does not match receipt currency "
            f"'{receipt.price.currency}'."
        )
    issued = (
        receipt.checked_at
        if receipt.checked_at.tzinfo is not None
        else receipt.checked_at.replace(tzinfo=UTC)
    )
    exp = expires_at if expires_at.tzinfo is not None else expires_at.replace(tzinfo=UTC)
    if exp <= issued:
        raise ValueError("Mandate expires_at must be strictly later than receipt.checked_at.")

    sku_sha256 = hashlib.sha256(
        f"{receipt.seller_key}:{receipt.variant_id}".encode()
    ).hexdigest()
    priv_bytes = base64.b64decode(private_key_b64)
    private_key = Ed25519PrivateKey.from_private_bytes(priv_bytes)

    draft = PurchaseMandateDraft(
        mandate_id=mandate_id,
        receipt_id=receipt.receipt_id,
        seller_key=receipt.seller_key,
        variant_id=receipt.variant_id,
        sku_sha256=sku_sha256,
        max_price=max_price,
        requires_human_approval=requires_human_approval,
        issued_at=issued,
        expires_at=exp,
        signature_b64="pending",
    )
    canonical = canonical_json_bytes(_unsigned_mandate_dict(draft))
    sig_b64 = base64.b64encode(private_key.sign(canonical)).decode("ascii")
    return draft.model_copy(update={"signature_b64": sig_b64})


def verify_purchase_mandate_draft(
    mandate: PurchaseMandateDraft,
    public_key_b64: str,
    *,
    now: datetime | None = None,
) -> tuple[bool, str | None]:
    """Fail-closed Ed25519 signature + expiry verification for an AP2 PurchaseMandateDraft."""
    check_now = now or datetime.now(UTC)
    if check_now.tzinfo is None:
        check_now = check_now.replace(tzinfo=UTC)
    exp = (
        mandate.expires_at
        if mandate.expires_at.tzinfo is not None
        else mandate.expires_at.replace(tzinfo=UTC)
    )
    if check_now >= exp:
        return False, "mandate_expired"

    expected_sku = hashlib.sha256(
        f"{mandate.seller_key}:{mandate.variant_id}".encode()
    ).hexdigest()
    if mandate.sku_sha256 != expected_sku:
        return False, "sku_hash_mismatch"

    try:
        pub_bytes = base64.b64decode(public_key_b64)
        public_key = Ed25519PublicKey.from_public_bytes(pub_bytes)
        sig_bytes = base64.b64decode(mandate.signature_b64)
        canonical = canonical_json_bytes(_unsigned_mandate_dict(mandate))
        public_key.verify(sig_bytes, canonical)
        return True, None
    except (InvalidSignature, ValueError):
        return False, "invalid_signature"
