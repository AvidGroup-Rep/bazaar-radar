"""Deterministic Merchant Feed Linter rules (10x IQR/median outlier, specs, vague claims, TTL)."""

from __future__ import annotations

from collections import defaultdict
from datetime import UTC, datetime, timedelta
from pathlib import Path
from statistics import median
from typing import Any

from bazaar_radar.linter.models import FeedItemInput, LintIssue, LintReport
from bazaar_radar.normalizer.currency import parse_money
from bazaar_radar.normalizer.engine import normalize_text
from bazaar_radar.normalizer.locale_loader import load_locale


def _resolve_numeric_price(
    item: FeedItemInput, locale: str, locales_dir: Path | None
) -> int | None:
    if isinstance(item.price, (int, float)):
        return round(item.price)
    parsed = parse_money(
        item.price,
        locale=locale,
        convert_rial_to_toman=False,
        locales_dir=locales_dir,
    )
    return parsed.amount_minor if parsed is not None else None


def lint_feed(
    items: list[FeedItemInput],
    *,
    locale: str = "en",
    max_price_age_hours: int = 24,
    now: datetime | None = None,
    locales_dir: Path | None = None,
) -> LintReport:
    """Run deterministic merchant feed lint checks using locale-pack rules."""
    pack = load_locale(locale, locales_dir)
    msgs = pack.messages
    check_now = now or datetime.now(UTC)
    ttl_delta = timedelta(hours=max_price_age_hours)

    issues: list[LintIssue] = []

    # 1. Resolve prices per category for 10x currency-scale outlier check
    category_prices: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for item in items:
        price_val = _resolve_numeric_price(item, locale=pack.locale, locales_dir=locales_dir)
        if price_val is not None and price_val > 0:
            category_prices[item.category.strip().lower()].append((item.item_id, price_val))

    for _cat, entries in category_prices.items():
        if len(entries) < 5:
            continue
        med = median(p for _, p in entries)
        if med <= 0:
            continue
        for item_id, price_val in entries:
            is_tenth = 0.08 * med <= price_val <= 0.13 * med
            is_tenfold = 8.0 * med <= price_val <= 13.0 * med
            if is_tenth or is_tenfold:
                issues.append(
                    LintIssue(
                        item_id=item_id,
                        code="CURRENCY_SCALE_MISMATCH_10X",
                        severity="error",
                        message=msgs["issue_currency_scale_10x"],
                        field="price",
                    )
                )

    # 2. Pre-normalize vague terms once per category (avoids O(items * terms) normalization)
    compiled_vague: dict[str, list[tuple[str, str, str]]] = {
        cat_name: [
            (str(v["phrase"]), normalize_text(str(v["phrase"])), str(v["requires_spec"]))
            for v in spec_cfg.get("vague_terms", [])
        ]
        for cat_name, spec_cfg in pack.category_specs.items()
    }

    # 3. Per-item spec completeness, vague claims, and freshness TTL
    for item in items:
        cat_key = item.category.strip().lower()
        cat_spec: dict[str, Any] | None = pack.category_specs.get(cat_key)

        if cat_spec is not None:
            for spec in cat_spec["required_specs"]:
                spec_key = str(spec["key"])
                val = item.attributes.get(spec_key)
                if val is None or val == "":
                    issues.append(
                        LintIssue(
                            item_id=item.item_id,
                            code="MISSING_REQUIRED_SPEC",
                            severity="error",
                            message=msgs["issue_missing_required_spec"].format(spec_key=spec_key),
                            field=f"attributes.{spec_key}",
                        )
                    )
                elif spec["type"] == "number" and (
                    isinstance(val, bool) or not isinstance(val, (int, float))
                ):
                    issues.append(
                        LintIssue(
                            item_id=item.item_id,
                            code="INVALID_SPEC_TYPE",
                            severity="error",
                            message=msgs["issue_missing_required_spec"].format(spec_key=spec_key),
                            field=f"attributes.{spec_key}",
                        )
                    )
                elif (
                    spec["type"] == "enum"
                    and "allowed_values" in spec
                    and str(val) not in spec["allowed_values"]
                ):
                    issues.append(
                        LintIssue(
                            item_id=item.item_id,
                            code="INVALID_SPEC_ENUM",
                            severity="warning",
                            message=msgs["issue_missing_required_spec"].format(spec_key=spec_key),
                            field=f"attributes.{spec_key}",
                        )
                    )

            vague_entries = compiled_vague.get(cat_key, [])
            if vague_entries:
                norm_title = normalize_text(item.title)
                for phrase, norm_phrase, req_spec in vague_entries:
                    if norm_phrase in norm_title and not item.attributes.get(req_spec):
                        issues.append(
                            LintIssue(
                                item_id=item.item_id,
                                code="VAGUE_CLAIM_WITHOUT_SPEC",
                                severity="warning",
                                message=msgs["issue_vague_claim"].format(
                                    phrase=phrase, spec_key=req_spec
                                ),
                                field="title",
                            )
                        )

        if item.observed_at is not None:
            obs = (
                item.observed_at
                if item.observed_at.tzinfo is not None
                else item.observed_at.replace(tzinfo=UTC)
            )
            if check_now - obs > ttl_delta:
                issues.append(
                    LintIssue(
                        item_id=item.item_id,
                        code="STALE_PRICE_OBSERVATION",
                        severity="warning",
                        message=msgs["issue_stale_price"].format(max_hours=max_price_age_hours),
                        field="observed_at",
                    )
                )

    error_count = sum(1 for i in issues if i.severity == "error")
    warning_count = sum(1 for i in issues if i.severity == "warning")
    return LintReport(
        locale=pack.locale,
        total_items=len(items),
        error_count=error_count,
        warning_count=warning_count,
        passed=error_count == 0,
        issues=issues,
    )
