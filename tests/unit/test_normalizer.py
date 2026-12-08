"""Unit tests for multilingual normalizer and deterministic currency parser."""

from __future__ import annotations

import pytest

from bazaar_radar.errors import BazaarRadarError
from bazaar_radar.normalizer.currency import parse_money
from bazaar_radar.normalizer.engine import normalize_query, normalize_text
from bazaar_radar.normalizer.locale_loader import list_available_locales, load_locale


def test_locale_loader_lists_and_validates() -> None:
    locales = list_available_locales()
    assert "en" in locales
    assert "fa" in locales
    en_pack = load_locale("en")
    fa_pack = load_locale("fa")
    assert en_pack.direction == "ltr"
    assert fa_pack.direction == "rtl"

    with pytest.raises(BazaarRadarError) as exc_info:
        load_locale("zz")
    assert exc_info.value.problem.status == 400
    assert "zz" in exc_info.value.problem.detail


def test_normalize_text_persian_arabic_and_bidi() -> None:
    raw = "\u200fشارژر\u200cفست   تايپ كابل ۱۲۳٤٥"
    assert normalize_text(raw) == "شارژر فست تایپ کابل 12345"


def test_normalize_query_persian_synonyms_and_price() -> None:
    result = normalize_query("شارژر فست شارژ تایپ سی تا ۲.۵ میلیون تومان", locale="fa")
    assert "charger" in result.canonical_terms
    assert "fast_charging" in result.canonical_terms
    assert "usb_c" in result.canonical_terms
    assert result.extracted_money is not None
    assert result.extracted_money.currency == "IRT"
    assert result.extracted_money.amount_minor == 2_500_000
    assert result.extracted_money.was_converted_from_rial is False


def test_normalize_query_english_synonyms_and_usd() -> None:
    result = normalize_query("Fast charge Type-C powerbank under $49.99", locale="en")
    assert "fast_charging" in result.canonical_terms
    assert "usb_c" in result.canonical_terms
    assert "power_bank" in result.canonical_terms
    assert result.extracted_money is not None
    assert result.extracted_money.currency == "USD"
    assert result.extracted_money.amount_minor == 4999


def test_rial_to_toman_deterministic_conversion() -> None:
    money = parse_money("۲۵,۰۰۰,۰۰۰ ریال", locale="fa")
    assert money is not None
    assert money.currency == "IRT"
    assert money.amount_minor == 2_500_000
    assert money.was_converted_from_rial is True

    raw_rial = parse_money("25,000,000 ریال", locale="fa", convert_rial_to_toman=False)
    assert raw_rial is not None
    assert raw_rial.currency == "IRR"
    assert raw_rial.amount_minor == 25_000_000
    assert raw_rial.was_converted_from_rial is False


def test_euro_and_multiplier_en() -> None:
    money = parse_money("€1.2k", locale="en")
    assert money is not None
    assert money.currency == "EUR"
    assert money.amount_minor == 120_000
