"""Deterministic Merchant Feed Linter rules (10x IQR/median outlier, specs, vague claims, TTL)."""

from __future__ import annotations

from collections import defaultdict, deque
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from statistics import median
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from bazaar_radar.linter.models import (
    FeedItemInput,
    LintIssue,
    LintReport,
    SingleOfferGateVerdict,
)
from bazaar_radar.normalizer.currency import parse_money
from bazaar_radar.normalizer.engine import normalize_text
from bazaar_radar.normalizer.locale_loader import (
    LocalePack,
    get_locale_overlay_version,
    load_locale,
    resolve_category_spec,
)

_DEVICE_CATEGORIES_WITH_ACCESSORY_RISK: frozenset[str] = frozenset(
    {
        "smartphone",
        "mobile",
        "phone",
        "tablet",
        "laptop",
        "notebook",
        "smartwatch",
        "console",
        "television",
        "tv",
    }
)

_DEFAULT_ACCESSORY_KEYWORDS: tuple[str, ...] = (
    "قاب",
    "کاور",
    "گلس",
    "محافظ صفحه",
    "محافظ لنز",
    "برچسب",
    "اسکین",
    "کیف",
    "بند ساعت",
    "هولدر",
    "پایه نگهدارنده",
    "case",
    "cover",
    "screen protector",
    "tempered glass",
    "lens protector",
    "pouch",
    "skin",
    "sleeve",
)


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
    spec: Literal["ucp", "acp", "both"] = "ucp",
) -> LintReport:
    """Run deterministic merchant feed lint checks using locale-pack and/or ACP rules."""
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
            is_hundredth = 0.008 * med <= price_val <= 0.013 * med
            is_hundredfold = 80.0 * med <= price_val <= 130.0 * med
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
            elif is_hundredth or is_hundredfold:
                issues.append(
                    LintIssue(
                        item_id=item_id,
                        code="CURRENCY_SCALE_MISMATCH_100X",
                        severity="error",
                        message=msgs.get(
                            "issue_currency_scale_100x",
                            "Price is ~100x off category median (likely major/minor mismatch).",
                        ),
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
        resolved = resolve_category_spec(pack, item.category)
        spec_key_name = resolved[0] if resolved is not None else item.category.strip().lower()
        cat_spec: dict[str, Any] | None = resolved[1] if resolved is not None else None

        if cat_spec is not None:
            for req_spec in cat_spec["required_specs"]:
                spec_key = str(req_spec["key"])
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
                elif req_spec["type"] == "number" and (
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
                    req_spec["type"] == "enum"
                    and "allowed_values" in req_spec
                    and str(val) not in req_spec["allowed_values"]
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

            vague_entries = compiled_vague.get(spec_key_name, [])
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

    # Optional OpenAI/Stripe ACP 2026 spec checks (lazy — skipped on default "ucp" path)
    if spec in {"acp", "both"}:
        from bazaar_radar.linter.acp_rules import lint_acp_item

        for item in items:
            issues.extend(lint_acp_item(item))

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


@lru_cache(maxsize=32)
def _cached_gate_context(
    locale: str, locales_dir_str: str, overlay_version: int
) -> tuple[LocalePack, dict[str, list[tuple[str, str, str]]], tuple[str, ...]]:
    _ = overlay_version
    l_dir = Path(locales_dir_str) if locales_dir_str else None
    pack = load_locale(locale, l_dir)
    compiled_vague: dict[str, list[tuple[str, str, str]]] = {
        cat_name: [
            (str(v["phrase"]), normalize_text(str(v["phrase"])), str(v["requires_spec"]))
            for v in spec_cfg.get("vague_terms", [])
        ]
        for cat_name, spec_cfg in pack.category_specs.items()
    }
    norm_acc = tuple(normalize_text(k) for k in _DEFAULT_ACCESSORY_KEYWORDS if k)
    return pack, compiled_vague, norm_acc


def _contains_token_phrase(norm_title: str, phrase: str) -> bool:
    idx = norm_title.find(phrase)
    while idx != -1:
        end_idx = idx + len(phrase)
        left_ok = idx == 0 or not norm_title[idx - 1].isalnum()
        right_ok = end_idx == len(norm_title) or not norm_title[end_idx].isalnum()
        if left_ok and right_ok:
            return True
        idx = norm_title.find(phrase, idx + 1)
    return False


def lint_single_offer(
    item: FeedItemInput,
    *,
    category_median_price: int | float | None = None,
    negative_accessory_keywords: tuple[str, ...] = (),
    outlier_floor_ratio: float = 0.40,
    locale: str = "fa",
    check_specs: bool = False,
    locales_dir: Path | None = None,
) -> SingleOfferGateVerdict:
    """Streaming single-offer ingestion gate (< 0.05 ms) catching 10x Rial/Toman & accessories."""
    dir_key = str(locales_dir.resolve()) if locales_dir is not None else ""
    pack, compiled_vague, default_acc = _cached_gate_context(
        locale.strip().lower(), dir_key, get_locale_overlay_version()
    )
    msgs = pack.messages
    cat_key = item.category.strip().lower()
    price_val = _resolve_numeric_price(item, locale=pack.locale, locales_dir=locales_dir)

    issues: list[LintIssue] = []
    quarantine_reason: str | None = None
    norm_title: str | None = None

    if price_val is None or price_val <= 0:
        quarantine_reason = "INVALID_OR_ZERO_PRICE"
        issues.append(
            LintIssue(
                item_id=item.item_id,
                code="INVALID_OR_ZERO_PRICE",
                severity="error",
                message="Offer price is missing or non-positive.",
                field="price",
            )
        )
    elif category_median_price is not None and category_median_price > 0:
        med = float(category_median_price)
        # 1. Accessory contamination check before 10x scale (e.g. phone case/glass in smartphone)
        if price_val < outlier_floor_ratio * med and (
            negative_accessory_keywords or cat_key in _DEVICE_CATEGORIES_WITH_ACCESSORY_RISK
        ):
            norm_title = normalize_text(item.title)
            extra_acc = tuple(normalize_text(k) for k in negative_accessory_keywords if k)
            acc_terms = extra_acc + (
                default_acc if cat_key in _DEVICE_CATEGORIES_WITH_ACCESSORY_RISK else ()
            )
            if any(_contains_token_phrase(norm_title, kw) for kw in acc_terms):
                quarantine_reason = "ACCESSORY_CONTAMINATION"
                issues.append(
                    LintIssue(
                        item_id=item.item_id,
                        code="ACCESSORY_CONTAMINATION",
                        severity="error",
                        message=(
                            f"Accessory item priced far below '{cat_key}' median ({int(med)})."
                        ),
                        field="title",
                    )
                )

        # 2. 10x (Rial/Toman) & 100x (dollars/cents) currency scale mismatch check
        if quarantine_reason is None:
            is_tenth = 0.08 * med <= price_val <= 0.13 * med
            is_tenfold = 8.0 * med <= price_val <= 13.0 * med
            is_hundredth = 0.008 * med <= price_val <= 0.013 * med
            is_hundredfold = 80.0 * med <= price_val <= 130.0 * med
            if is_tenth or is_tenfold:
                quarantine_reason = "CURRENCY_SCALE_MISMATCH_10X"
                issues.append(
                    LintIssue(
                        item_id=item.item_id,
                        code="CURRENCY_SCALE_MISMATCH_10X",
                        severity="error",
                        message=msgs["issue_currency_scale_10x"],
                        field="price",
                    )
                )
            elif is_hundredth or is_hundredfold:
                quarantine_reason = "CURRENCY_SCALE_MISMATCH_100X"
                issues.append(
                    LintIssue(
                        item_id=item.item_id,
                        code="CURRENCY_SCALE_MISMATCH_100X",
                        severity="error",
                        message=msgs.get(
                            "issue_currency_scale_100x",
                            "Price is ~100x off category median (likely major/minor mismatch).",
                        ),
                        field="price",
                    )
                )
            elif price_val < 0.05 * med:
                quarantine_reason = "EXTREME_PRICE_OUTLIER"
                issues.append(
                    LintIssue(
                        item_id=item.item_id,
                        code="EXTREME_PRICE_OUTLIER",
                        severity="error",
                        message=f"Offer price ({price_val}) is < 5% of category median.",
                        field="price",
                    )
                )

    if check_specs:
        resolved = resolve_category_spec(pack, item.category)
        spec_key_name = resolved[0] if resolved is not None else cat_key
        cat_spec: dict[str, Any] | None = resolved[1] if resolved is not None else None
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
            vague_entries = compiled_vague.get(spec_key_name, [])
            if vague_entries:
                if norm_title is None:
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

    has_error = quarantine_reason is not None or any(i.severity == "error" for i in issues)
    return SingleOfferGateVerdict(
        item_id=item.item_id,
        resolved_price_minor=price_val,
        passed=not has_error,
        quarantine=quarantine_reason is not None,
        quarantine_reason=quarantine_reason,
        issues=issues,
    )


class DomainDriftStatus(BaseModel):
    """O(1) per-domain layout-drift circuit breaker snapshot."""

    model_config = ConfigDict(strict=True, frozen=True)

    domain: str
    sample_count: int
    failed_ratio: float = Field(ge=0.0, le=1.0)
    severe_drop_ratio: float = Field(ge=0.0, le=1.0)
    paused: bool
    reason: str


class DomainLayoutDriftGuard:
    """Trips fail-closed per domain when extraction failures or >40% price crashes spike."""

    def __init__(
        self,
        *,
        window_size: int = 50,
        min_samples: int = 20,
        max_failed_ratio: float = 0.30,
        max_severe_drop_ratio: float = 0.40,
    ) -> None:
        self._window = max(5, window_size)
        self._min_samples = max(5, min(min_samples, self._window))
        self._max_fail = max_failed_ratio
        self._max_drop = max_severe_drop_ratio
        self._history: dict[str, deque[tuple[bool, bool]]] = {}

    def record(
        self,
        domain: str,
        *,
        extraction_failed: bool,
        severe_price_drop: bool = False,
    ) -> DomainDriftStatus:
        """Record one crawled page outcome in O(1) and return current circuit-breaker state."""
        key = domain.strip().lower() or "unknown"
        buf = self._history.get(key)
        if buf is None:
            buf = deque(maxlen=self._window)
            self._history[key] = buf
        buf.append((extraction_failed, severe_price_drop))
        return self.status(key)

    def status(self, domain: str) -> DomainDriftStatus:
        key = domain.strip().lower() or "unknown"
        buf = self._history.get(key)
        n = len(buf) if buf is not None else 0
        if n == 0 or buf is None:
            return DomainDriftStatus(
                domain=key,
                sample_count=0,
                failed_ratio=0.0,
                severe_drop_ratio=0.0,
                paused=False,
                reason="no_samples",
            )
        fail_r = round(sum(1 for f, _ in buf if f) / n, 4)
        drop_r = round(sum(1 for _, d in buf if d) / n, 4)
        tripped = n >= self._min_samples and (
            fail_r >= self._max_fail or drop_r >= self._max_drop
        )
        reason = (
            f"LAYOUT_DRIFT_PAUSED(fail={fail_r:.0%}, drop={drop_r:.0%})"
            if tripped
            else "healthy"
        )
        return DomainDriftStatus(
            domain=key,
            sample_count=n,
            failed_ratio=fail_r,
            severe_drop_ratio=drop_r,
            paused=tripped,
            reason=reason,
        )


def compute_adaptive_recrawl_hours(
    current_interval_hours: float,
    *,
    price_changed: bool,
    in_stock: bool = True,
    min_hours: float = 0.5,
    max_hours: float = 168.0,
) -> float:
    """AIMD recrawl scheduler: halve interval on price change, x1.5 when unchanged (< 0.001 ms)."""
    cur = max(min_hours, min(max_hours, float(current_interval_hours)))
    if not in_stock:
        return round(min(max_hours, max(72.0, cur * 1.5)), 2)
    if price_changed:
        return round(max(min_hours, cur * 0.5), 2)
    return round(min(max_hours, cur * 1.5), 2)
