"""Property-based tests (Hypothesis) proving deterministic currency invariants."""

from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

from bazaar_radar.normalizer.currency import parse_money

_PERSIAN_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


@settings(max_examples=100)
@given(toman=st.integers(min_value=1, max_value=500_000_000))
def test_rial_toman_exact_10x_equivalence(toman: int) -> None:
    """Any Toman amount equals 10x Rial after deterministic conversion."""
    rial = toman * 10
    parsed_toman = parse_money(f"{toman:,} تومان", locale="fa")
    parsed_rial = parse_money(f"{rial:,} ریال", locale="fa")

    assert parsed_toman is not None
    assert parsed_rial is not None
    assert parsed_toman.currency == "IRT"
    assert parsed_rial.currency == "IRT"
    assert parsed_toman.amount_minor == parsed_rial.amount_minor == toman
    assert parsed_toman.was_converted_from_rial is False
    assert parsed_rial.was_converted_from_rial is True


@settings(max_examples=100)
@given(amount=st.integers(min_value=1, max_value=100_000_000))
def test_persian_and_ascii_digits_parse_identically(amount: int) -> None:
    ascii_str = f"{amount:,} تومان"
    persian_str = ascii_str.translate(_PERSIAN_DIGITS)

    m_ascii = parse_money(ascii_str, locale="fa")
    m_persian = parse_money(persian_str, locale="fa")

    assert m_ascii is not None
    assert m_persian is not None
    assert m_ascii.amount_minor == m_persian.amount_minor == amount
    assert m_ascii.currency == m_persian.currency == "IRT"


@settings(max_examples=100)
@given(
    dollars=st.integers(min_value=0, max_value=100_000),
    cents=st.integers(min_value=0, max_value=99),
)
def test_usd_minor_units_exact_cents(dollars: int, cents: int) -> None:
    text = f"${dollars:,}.{cents:02d}"
    money = parse_money(text, locale="en")
    assert money is not None
    assert money.currency == "USD"
    assert money.amount_minor == dollars * 100 + cents
    assert money.was_converted_from_rial is False
