"""W3C PROV-O Decision Receipt with RFC 8785 canonical JSON and Ed25519 sign/verify."""

from __future__ import annotations

import base64
import json
from datetime import datetime
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from bazaar_radar.models import EvidenceClaim, NormalizedMoney, SignedDecisionReceipt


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
