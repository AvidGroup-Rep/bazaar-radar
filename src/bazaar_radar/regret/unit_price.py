"""Deterministic bilingual unit-price normalizer and shrinkflation detector (< 0.1 ms)."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from bazaar_radar.normalizer.engine import normalize_text

UnitFamily = Literal["mass", "volume", "count", "length"]

# Compound pack expressions: e.g., "3 x 50ml", "2 × 250 گرم", "بسته 3 عددی 100 میل"
_COMPOUND_RE = re.compile(
    r"\b(\d{1,3})\s*(?:x|×|\*)\s*(\d+(?:\.\d+)?)\s*"
    r"(kg|g|gr|ml|l|cm|m|گرم|کیلوگرم|کیلو|میل|میلی\s*لیتر|لیتر|متر|سانتی\s*متر|سانت)\b"
)
_MASS_RE = re.compile(r"\b(\d+(?:\.\d+)?)\s*(kg|g|gr|گرم|کیلوگرم|کیلو)\b")
_VOL_RE = re.compile(r"\b(\d+(?:\.\d+)?)\s*(ml|l|میل|میلی\s*لیتر|لیتر)\b")
_LEN_RE = re.compile(r"\b(\d+(?:\.\d+)?)\s*(cm|m|متر|سانتی\s*متر|سانت)\b")
_COUNT_RE = re.compile(
    r"(?:\b(?:pack\s*of|بسته|پک)\s*(\d{1,4})(?:\s*(?:عددی|تایی|pcs?))?\b"
    r"|\b(\d{1,4})\s*(?:-?\s*pack|pcs?|count|عددی|تایی|عدد)\b)"
)


class ParsedQuantity(BaseModel):
    """Normalized net quantity extracted from a product title or spec string."""

    model_config = ConfigDict(strict=True, frozen=True)

    amount: float = Field(gt=0.0)
    unit_family: UnitFamily
    base_value: float = Field(gt=0.0)
    display_unit: str


class UnitPriceMetrics(BaseModel):
    """Standardized price per reference unit (per 100g, 100ml, 1pc, or 1m)."""

    model_config = ConfigDict(strict=True, frozen=True)

    total_price_minor: int = Field(ge=0)
    currency: str
    quantity: ParsedQuantity
    unit_price_minor: float = Field(ge=0.0)
    display_unit: str


class ShrinkflationVerdict(BaseModel):
    """Comparison verdict detecting hidden pack-size reduction (shrinkflation)."""

    model_config = ConfigDict(strict=True, frozen=True)

    is_shrinkflation: bool
    quantity_drop_pct: float
    effective_unit_price_increase_pct: float
    reason_code: str
    explanation: str


def _unit_to_family_and_scale(unit: str) -> tuple[UnitFamily, float, str]:
    if unit in {"kg", "کیلوگرم", "کیلو"}:
        return "mass", 1000.0, "100g"
    if unit in {"g", "gr", "گرم"}:
        return "mass", 1.0, "100g"
    if unit in {"l", "لیتر"}:
        return "volume", 1000.0, "100ml"
    if unit in {"ml", "میل", "میلی لیتر"} or unit.startswith("میلی"):
        return "volume", 1.0, "100ml"
    if unit in {"m", "متر"}:
        return "length", 100.0, "1m"
    return "length", 1.0, "1m"


def extract_net_quantity(text: str) -> ParsedQuantity | None:
    """Extract normalized net quantity (mass/volume/length/count) in < 0.05 ms."""
    norm = normalize_text(text)

    # 1. Compound multi-pack quantity first (e.g. "3 x 50ml" -> 150ml)
    m_comp = _COMPOUND_RE.search(norm)
    if m_comp:
        mult = float(m_comp.group(1))
        val = float(m_comp.group(2))
        unit = m_comp.group(3)
        if mult > 0 and val > 0:
            family, scale, display = _unit_to_family_and_scale(unit)
            base_val = mult * val * scale
            return ParsedQuantity(
                amount=round(mult * val, 4),
                unit_family=family,
                base_value=round(base_val, 4),
                display_unit=display,
            )

    # 2. Volume
    m_vol = _VOL_RE.search(norm)
    if m_vol:
        val = float(m_vol.group(1))
        unit = m_vol.group(2)
        if val > 0:
            family, scale, display = _unit_to_family_and_scale(unit)
            return ParsedQuantity(
                amount=val,
                unit_family=family,
                base_value=round(val * scale, 4),
                display_unit=display,
            )

    # 3. Mass (ignore cellular network tokens like 2g/3g/4g/5g)
    for m_mass in _MASS_RE.finditer(norm):
        raw_num = m_mass.group(1)
        unit = m_mass.group(2)
        if unit == "g" and raw_num in {"2", "3", "4", "5"}:
            continue
        val = float(raw_num)
        if val > 0:
            family, scale, display = _unit_to_family_and_scale(unit)
            return ParsedQuantity(
                amount=val,
                unit_family=family,
                base_value=round(val * scale, 4),
                display_unit=display,
            )

    # 4. Length
    m_len = _LEN_RE.search(norm)
    if m_len:
        val = float(m_len.group(1))
        unit = m_len.group(2)
        if val > 0:
            family, scale, display = _unit_to_family_and_scale(unit)
            return ParsedQuantity(
                amount=val,
                unit_family=family,
                base_value=round(val * scale, 4),
                display_unit=display,
            )

    # 5. Count / Pack size
    m_cnt = _COUNT_RE.search(norm)
    if m_cnt:
        raw_cnt = m_cnt.group(1) or m_cnt.group(2)
        if raw_cnt:
            cnt = float(raw_cnt)
            if cnt > 0:
                return ParsedQuantity(
                    amount=cnt,
                    unit_family="count",
                    base_value=cnt,
                    display_unit="1pc",
                )

    return None


def compute_unit_price(
    price_minor: int,
    currency: str,
    text: str,
) -> UnitPriceMetrics | None:
    """Compute standardized price per 100g, 100ml, 1pc, or 1m."""
    if price_minor < 0:
        return None
    qty = extract_net_quantity(text)
    if qty is None:
        return None

    ref_scale = 100.0 if qty.unit_family in {"mass", "volume", "length"} else 1.0
    unit_price = round((price_minor / qty.base_value) * ref_scale, 4)
    return UnitPriceMetrics(
        total_price_minor=price_minor,
        currency=currency,
        quantity=qty,
        unit_price_minor=unit_price,
        display_unit=qty.display_unit,
    )


def detect_shrinkflation(
    current_price_minor: int,
    current_text: str,
    prior_price_minor: int,
    prior_text: str,
    *,
    currency: str = "IRR",
) -> ShrinkflationVerdict | None:
    """Detect hidden shrinkflation where pack size drops >= 5% and unit price rises >= 5%."""
    cur = compute_unit_price(current_price_minor, currency, current_text)
    prev = compute_unit_price(prior_price_minor, currency, prior_text)
    if cur is None or prev is None:
        return None
    if cur.quantity.unit_family != prev.quantity.unit_family:
        return None
    if prev.quantity.base_value <= 0 or prev.unit_price_minor <= 0:
        return None

    qty_drop_pct = round(
        ((prev.quantity.base_value - cur.quantity.base_value) / prev.quantity.base_value) * 100.0,
        2,
    )
    unit_inc_pct = round(
        ((cur.unit_price_minor - prev.unit_price_minor) / prev.unit_price_minor) * 100.0,
        2,
    )

    if qty_drop_pct >= 5.0 and unit_inc_pct >= 5.0:
        return ShrinkflationVerdict(
            is_shrinkflation=True,
            quantity_drop_pct=qty_drop_pct,
            effective_unit_price_increase_pct=unit_inc_pct,
            reason_code="SHRINKFLATION_DETECTED",
            explanation=(
                f"Pack size shrunk by {qty_drop_pct:.1f}% while effective price per "
                f"{cur.display_unit} increased by {unit_inc_pct:.1f}%."
            ),
        )

    return ShrinkflationVerdict(
        is_shrinkflation=False,
        quantity_drop_pct=qty_drop_pct,
        effective_unit_price_increase_pct=unit_inc_pct,
        reason_code="NO_SHRINKFLATION",
        explanation="No shrinkflation detected across compared pack sizes.",
    )
