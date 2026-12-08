"""Deterministic multilingual currency parser (IRR/IRT/USD/EUR)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from functools import lru_cache
from pathlib import Path
from typing import cast

from bazaar_radar.config import get_settings
from bazaar_radar.models import CurrencyCode, NormalizedMoney
from bazaar_radar.normalizer.locale_loader import LocalePack, load_locale

_DIGIT_AND_CHAR_MAP = str.maketrans(
    {
        "۰": "0",
        "۱": "1",
        "۲": "2",
        "۳": "3",
        "۴": "4",
        "۵": "5",
        "۶": "6",
        "۷": "7",
        "۸": "8",
        "۹": "9",
        "٠": "0",
        "١": "1",
        "٢": "2",
        "٣": "3",
        "٤": "4",
        "٥": "5",
        "٦": "6",
        "٧": "7",
        "٨": "8",
        "٩": "9",
        "ي": "ی",
        "ى": "ی",
        "ك": "ک",
        "\u200c": " ",
        "\u200e": "",
        "\u200f": "",
        "\u202a": "",
        "\u202b": "",
        "\u202c": "",
        "\u202d": "",
        "\u202e": "",
        "\u2066": "",
        "\u2067": "",
        "\u2068": "",
        "\u2069": "",
    }
)

_WHITESPACE_RE = re.compile(r"\s+")


def _pre_normalize(text: str) -> str:
    return _WHITESPACE_RE.sub(" ", text.translate(_DIGIT_AND_CHAR_MAP)).strip().lower()


def _token_pattern(tokens: list[str], *, allow_leading_digit: bool = False) -> str:
    """Build an alternation regex for tokens, enforcing word boundaries on alpha tokens."""
    parts: list[str] = []
    left = r"(?<![A-Za-z\u0600-\u06FF_])" if allow_leading_digit else r"(?<!\w)"
    for tok in sorted(tokens, key=len, reverse=True):
        escaped = re.escape(tok)
        if any(ch.isalnum() for ch in tok):
            parts.append(rf"{left}{escaped}(?!\w)")
        else:
            parts.append(escaped)
    return "|".join(parts)


@dataclass(frozen=True)
class _CompiledCurrencySpec:
    regex: re.Pattern[str]
    unit_map: dict[str, CurrencyCode]
    mult_map: dict[str, int]
    decimal_seps: frozenset[str]
    thousands_seps: frozenset[str]
    minor_scales: dict[str, int]
    default_currency: CurrencyCode
    rial_divisor: Decimal


@lru_cache(maxsize=16)
def _compiled_currency_spec(locale: str, locales_dir_str: str) -> _CompiledCurrencySpec:
    pack: LocalePack = load_locale(locale, Path(locales_dir_str))
    rules = pack.currency_rules

    unit_map: dict[str, CurrencyCode] = {
        _pre_normalize(k): cast(CurrencyCode, v) for k, v in rules["unit_aliases"].items()
    }
    mult_map: dict[str, int] = {_pre_normalize(k): int(v) for k, v in rules["multipliers"].items()}
    unit_pat = _token_pattern(list(unit_map), allow_leading_digit=True)
    mult_pat = _token_pattern(list(mult_map), allow_leading_digit=True)
    num_pat = r"\d+(?:[,٬]\d{3})*(?:[.٫/]\d+)?"

    pattern = (
        rf"(?:(?P<pre_unit>{unit_pat})\s*)?"
        rf"(?P<number>{num_pat})"
        rf"(?:\s*(?P<mult>{mult_pat}))?"
        rf"(?:\s*(?P<post_unit>{unit_pat}))?"
    )
    return _CompiledCurrencySpec(
        regex=re.compile(pattern),
        unit_map=unit_map,
        mult_map=mult_map,
        decimal_seps=frozenset(rules["decimal_separators"]),
        thousands_seps=frozenset(rules["thousands_separators"]),
        minor_scales={str(k): int(v) for k, v in rules.get("minor_unit_scale", {}).items()},
        default_currency=cast(CurrencyCode, rules["default_currency"]),
        rial_divisor=Decimal(int(rules["rial_to_toman_divisor"])),
    )


def _clean_number(
    raw_num: str, decimal_seps: frozenset[str], thousands_seps: frozenset[str]
) -> Decimal | None:
    cleaned = raw_num
    for sep in thousands_seps:
        if sep != " ":
            cleaned = cleaned.replace(sep, "")
    for sep in decimal_seps:
        if sep != ".":
            cleaned = cleaned.replace(sep, ".")
    try:
        value = Decimal(cleaned)
    except InvalidOperation:
        return None
    return value if value >= 0 else None


def parse_money(
    text: str,
    locale: str = "en",
    *,
    convert_rial_to_toman: bool = True,
    locales_dir: Path | None = None,
) -> NormalizedMoney | None:
    """Extract and deterministically normalize the first monetary amount in text."""
    normalized = _pre_normalize(text)
    if not normalized:
        return None

    root_str = str((locales_dir or get_settings().locales_dir).resolve())
    spec = _compiled_currency_spec(locale.strip().lower(), root_str)

    best_match: re.Match[str] | None = None
    for match in spec.regex.finditer(normalized):
        has_currency_signal = bool(
            match.group("pre_unit") or match.group("post_unit") or match.group("mult")
        )
        if has_currency_signal:
            best_match = match
            break
        if best_match is None:
            best_match = match

    if best_match is None:
        return None

    num_val = _clean_number(best_match.group("number"), spec.decimal_seps, spec.thousands_seps)
    if num_val is None:
        return None

    mult_token = best_match.group("mult")
    multiplier = Decimal(spec.mult_map[mult_token]) if mult_token else Decimal(1)

    unit_token = best_match.group("post_unit") or best_match.group("pre_unit")
    explicit_unit = unit_token is not None
    currency: CurrencyCode = spec.unit_map[unit_token] if unit_token else spec.default_currency

    value_major = num_val * multiplier
    was_converted = False
    if currency == "IRR" and convert_rial_to_toman:
        value_major = value_major / spec.rial_divisor
        currency = "IRT"
        was_converted = True

    scale = Decimal(spec.minor_scales.get(currency, 1))
    amount_minor = int((value_major * scale).quantize(Decimal("1"), rounding=ROUND_HALF_UP))

    confidence = 0.98 if explicit_unit else (0.85 if mult_token else 0.70)
    return NormalizedMoney(
        amount_minor=amount_minor,
        currency=currency,
        original_text=text.strip(),
        was_converted_from_rial=was_converted,
        confidence=confidence,
    )


__all__ = ["CurrencyCode", "NormalizedMoney", "parse_money"]
