"""GS1 GTIN check-digit validation and GS1 Digital Link URI parser (< 0.01 ms)."""

from __future__ import annotations

import re
from typing import Literal
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict

from bazaar_radar.normalizer.engine import normalize_text

GtinType = Literal["GTIN-8", "GTIN-12", "GTIN-13", "GTIN-14", "invalid"]

_VALID_GTIN_LENGTHS: dict[int, GtinType] = {
    8: "GTIN-8",
    12: "GTIN-12",
    13: "GTIN-13",
    14: "GTIN-14",
}

_STRIP_NON_DIGITS_RE = re.compile(r"[\s\-_]+")


class GtinValidationResult(BaseModel):
    """Deterministic GS1 Modulo-10 GTIN validation result."""

    model_config = ConfigDict(strict=True, frozen=True)

    raw: str
    normalized_gtin: str | None = None
    gtin_type: GtinType
    is_valid: bool
    reason: str | None = None


class Gs1DigitalLink(BaseModel):
    """Parsed GS1 Digital Link URI components (AI 01/10/17/21)."""

    model_config = ConfigDict(strict=True, frozen=True)

    gtin: str
    gtin_type: GtinType
    batch_lot: str | None = None
    serial: str | None = None
    expiry_yymmdd: str | None = None
    source_url: str


def _compute_gs1_check_digit(body_digits: str) -> int:
    """Compute official GS1 Modulo-10 check digit from right-to-left weights (3, 1, 3, ...)."""
    total = 0
    for idx, ch in enumerate(reversed(body_digits)):
        weight = 3 if (idx % 2 == 0) else 1
        total += (ord(ch) - 48) * weight
    return (10 - (total % 10)) % 10


def validate_gtin(code: str) -> GtinValidationResult:
    """Validate GTIN-8/12/13/14 length and GS1 Modulo-10 check digit (< 0.01 ms)."""
    norm = normalize_text(code)
    cleaned = _STRIP_NON_DIGITS_RE.sub("", norm)
    if not cleaned or not cleaned.isdigit():
        return GtinValidationResult(
            raw=code,
            gtin_type="invalid",
            is_valid=False,
            reason="non_numeric_characters",
        )

    gtin_type = _VALID_GTIN_LENGTHS.get(len(cleaned))
    if gtin_type is None:
        return GtinValidationResult(
            raw=code,
            gtin_type="invalid",
            is_valid=False,
            reason=f"unsupported_length:{len(cleaned)}",
        )

    expected = _compute_gs1_check_digit(cleaned[:-1])
    actual = ord(cleaned[-1]) - 48
    if actual != expected:
        return GtinValidationResult(
            raw=code,
            gtin_type="invalid",
            is_valid=False,
            reason=f"check_digit_mismatch:expected_{expected}_got_{actual}",
        )

    return GtinValidationResult(
        raw=code,
        normalized_gtin=cleaned,
        gtin_type=gtin_type,
        is_valid=True,
        reason=None,
    )


def parse_gs1_digital_link(url: str) -> Gs1DigitalLink | None:
    """Parse GS1 Digital Link URI (/01/<gtin> or /gtin/<gtin>) with optional AI qualifiers."""
    parsed = urlparse(url.strip())
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
        return None

    segments = [seg for seg in parsed.path.split("/") if seg]
    gtin_raw: str | None = None
    batch_lot: str | None = None
    serial: str | None = None
    expiry_yymmdd: str | None = None

    idx = 0
    while idx + 1 < len(segments):
        key = segments[idx].lower()
        val = segments[idx + 1]
        if key in {"01", "gtin"} and gtin_raw is None:
            gtin_raw = val
            idx += 2
        elif key in {"10", "lot"} and batch_lot is None:
            batch_lot = val
            idx += 2
        elif key in {"21", "ser", "serial"} and serial is None:
            serial = val
            idx += 2
        elif key in {"17", "exp"} and expiry_yymmdd is None and len(val) == 6 and val.isdigit():
            expiry_yymmdd = val
            idx += 2
        else:
            idx += 1

    if gtin_raw is None:
        return None

    check = validate_gtin(gtin_raw)
    if not check.is_valid or check.normalized_gtin is None:
        return None

    return Gs1DigitalLink(
        gtin=check.normalized_gtin,
        gtin_type=check.gtin_type,
        batch_lot=batch_lot,
        serial=serial,
        expiry_yymmdd=expiry_yymmdd,
        source_url=url.strip(),
    )
