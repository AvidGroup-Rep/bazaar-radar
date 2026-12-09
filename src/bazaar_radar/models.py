"""Core immutable domain DTOs shared across ports and modules."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

CurrencyCode = Literal["IRT", "IRR", "USD", "EUR"]

ClaimStatus = Literal[
    "verified_by_manufacturer",
    "seller_claimed",
    "geo_verified",
    "conflicting",
    "unknown",
]


class NormalizedMoney(BaseModel):
    """Deterministic normalized monetary value."""

    model_config = ConfigDict(strict=True, frozen=True)

    amount_minor: int = Field(ge=0)
    currency: CurrencyCode
    original_text: str = Field(min_length=1)
    was_converted_from_rial: bool = False
    confidence: float = Field(ge=0.0, le=1.0)


class EvidenceClaim(BaseModel):
    """W3C PROV-O style verifiable commerce evidence claim."""

    model_config = ConfigDict(strict=True, frozen=True)

    claim_key: str = Field(min_length=1)
    claim_label_i18n: dict[str, str]
    status: ClaimStatus
    source_uri: HttpUrl | None = None
    observed_at: datetime
    expires_at: datetime | None = None
    confidence: float = Field(ge=0.0, le=1.0)


class SignedDecisionReceipt(BaseModel):
    """Cryptographically signed W3C PROV-O decision receipt."""

    model_config = ConfigDict(strict=True, frozen=True)

    receipt_version: Literal["1.0.0"] = "1.0.0"
    receipt_id: str = Field(min_length=1)
    locale: str = Field(min_length=2)
    seller_key: str = Field(min_length=1)
    variant_id: str = Field(min_length=1)
    price: NormalizedMoney
    claims: list[EvidenceClaim]
    why_not: list[str]
    commercial_disclosure: dict[str, bool | str]
    checked_at: datetime
    signature_alg: Literal["Ed25519"] = "Ed25519"
    signature_b64: str = Field(min_length=1)


class PurchaseMandateDraft(BaseModel):
    """AP2-ready cryptographic purchase authorization draft (zero fund movement)."""

    model_config = ConfigDict(strict=True, frozen=True)

    protocol_profile: Literal["AP2-Mandate-Draft-v1"] = "AP2-Mandate-Draft-v1"
    mandate_id: str = Field(min_length=1)
    receipt_id: str = Field(min_length=1)
    seller_key: str = Field(min_length=1)
    variant_id: str = Field(min_length=1)
    sku_sha256: str = Field(min_length=64, max_length=64)
    max_price: NormalizedMoney
    requires_human_approval: bool = True
    issued_at: datetime
    expires_at: datetime
    signature_alg: Literal["Ed25519"] = "Ed25519"
    signature_b64: str = Field(min_length=1)
