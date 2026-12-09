"""Deterministic counterfeit, repack, and physical-sanity offer guard (< 0.2 ms)."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from bazaar_radar.normalizer.engine import normalize_text

_AUTHENTIC_CLAIM_RE = re.compile(
    r"\b(?:اصل|اصلی|اورجینال|ارجینال|original|authentic|genuine|official)\b"
)
_COUNTERFEIT_MARKER_RE = re.compile(
    r"(?:\b(?:های\s*کپی|طرح\s*اصلی|گرید\s*[abc]|ریپک|کپی|بدون\s*جعبه|"
    r"high\s*copy|replica|grade\s*[abc]|repack(?:ed)?|no\s*box|fake|clone|oem\s*copy)\b)"
)
_WEAK_WARRANTY_RE = re.compile(
    r"(?:\b(?:گارانتی\s*شرکتی|گارانتی\s*فروشگاه|بدون\s*گارانتی|"
    r"seller\s*warranty\s*only|no\s*warranty|shop\s*warranty)\b)"
)


class AuthenticitySignal(BaseModel):
    """Single deterministic authenticity or physical-sanity risk signal."""

    model_config = ConfigDict(strict=True, frozen=True)

    code: str
    severity: Literal["high", "medium", "low"]
    detail: str


class AuthenticityAssessment(BaseModel):
    """Aggregated counterfeit, repack, and physical-sanity risk verdict."""

    model_config = ConfigDict(strict=True, frozen=True)

    risk_level: Literal["low", "medium", "high"]
    risk_score: float = Field(ge=0.0, le=1.0)
    signals: list[AuthenticitySignal] = Field(default_factory=list)
    why_not_reasons: list[str] = Field(default_factory=list)


def assess_offer_authenticity(
    *,
    title: str,
    description: str = "",
    price_minor: int | None = None,
    category_median_minor: int | None = None,
    weight_g: float | None = None,
    capacity_mah: int | None = None,
    wattage_w: int | None = None,
) -> AuthenticityAssessment:
    """Assess counterfeit, repack, price-floor, and physical-sanity risks (< 0.2 ms)."""
    norm_title = normalize_text(title)
    norm_desc = normalize_text(description)
    combined = f"{norm_title} {norm_desc}".strip()

    signals: list[AuthenticitySignal] = []
    why_not: list[str] = []
    score = 0.0

    # 1. Counterfeit / repack lexical contradiction
    claims_authentic = bool(_AUTHENTIC_CLAIM_RE.search(norm_title))
    copy_match = _COUNTERFEIT_MARKER_RE.search(norm_desc or norm_title)
    if copy_match:
        marker = copy_match.group(0)
        if claims_authentic:
            signals.append(
                AuthenticitySignal(
                    code="COUNTERFEIT_LEXICAL_CONFLICT",
                    severity="high",
                    detail=(
                        f"Title claims authentic/original while listing mentions '{marker}'."
                    ),
                )
            )
            why_not.append(f"Title claims original but listing contains '{marker}'.")
            score += 0.65
        else:
            signals.append(
                AuthenticitySignal(
                    code="REPACK_OR_COPY_DISCLOSED",
                    severity="medium",
                    detail=f"Listing indicates non-standard/repack/copy status ('{marker}').",
                )
            )
            why_not.append(f"Listing indicates '{marker}' (verify authenticity before purchase).")
            score += 0.40

    # 2. Price floor anomaly (below 45% of category median, excluding 10x/100x currency typos)
    if (
        price_minor is not None
        and category_median_minor is not None
        and price_minor > 0
        and category_median_minor > 0
    ):
        ratio = price_minor / category_median_minor
        is_scale_typo = (0.08 <= ratio <= 0.13) or (0.008 <= ratio <= 0.013)
        if ratio < 0.45 and not is_scale_typo:
            pct_below = round((1.0 - ratio) * 100.0, 1)
            signals.append(
                AuthenticitySignal(
                    code="PRICE_FLOOR_ANOMALY",
                    severity="high",
                    detail=(
                        f"Price is {pct_below}% below category median "
                        "(strong counterfeit or bait-listing signal)."
                    ),
                )
            )
            why_not.append(f"Suspiciously cheap: {pct_below}% below market median.")
            score += 0.50

    # 3. Physical-sanity bounds (Li-Po energy density & GaN transformer mass)
    if capacity_mah is not None and weight_g is not None and capacity_mah >= 10000:
        min_plausible_g = capacity_mah * 0.013
        if weight_g < min_plausible_g:
            signals.append(
                AuthenticitySignal(
                    code="PHYSICAL_SPEC_IMPOSSIBLE",
                    severity="high",
                    detail=(
                        f"Claimed {capacity_mah}mAh at {weight_g:.0f}g is below physical "
                        f"Li-Po cell mass floor (~{min_plausible_g:.0f}g)."
                    ),
                )
            )
            why_not.append(
                f"Physically implausible powerbank spec ({capacity_mah}mAh at {weight_g:.0f}g)."
            )
            score += 0.60

    if wattage_w is not None and weight_g is not None and wattage_w >= 65 and weight_g < 45.0:
        signals.append(
            AuthenticitySignal(
                code="PHYSICAL_SPEC_IMPOSSIBLE",
                severity="high",
                detail=(
                    f"Claimed {wattage_w}W charger at {weight_g:.0f}g is below safe "
                    "GaN transformer/heatsink mass floor (~45g)."
                ),
            )
        )
        why_not.append(f"Physically implausible charger spec ({wattage_w}W at {weight_g:.0f}g).")
        score += 0.55

    # 4. Weak / unverifiable warranty signal
    w_match = _WEAK_WARRANTY_RE.search(combined)
    if w_match:
        signals.append(
            AuthenticitySignal(
                code="WEAK_WARRANTY_CLAIM",
                severity="low",
                detail=f"Listing uses unverifiable warranty wording ('{w_match.group(0)}').",
            )
        )
        score += 0.15

    clamped = round(min(1.0, score), 4)
    level: Literal["low", "medium", "high"]
    if clamped >= 0.60:
        level = "high"
    elif clamped >= 0.30:
        level = "medium"
    else:
        level = "low"

    return AuthenticityAssessment(
        risk_level=level,
        risk_score=clamped,
        signals=signals,
        why_not_reasons=why_not,
    )
