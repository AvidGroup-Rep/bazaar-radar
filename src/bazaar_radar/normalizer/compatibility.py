"""Declarative, sub-0.05ms compatibility and conflict engine (electronics & skincare)."""

from __future__ import annotations

from collections.abc import Sequence
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict

from bazaar_radar.config import get_settings
from bazaar_radar.normalizer.engine import normalize_text

CompatibilityDomain = Literal["electronics", "skincare"]
CompatibilitySeverity = Literal["conflict", "warning", "missing_accessory"]


class CompatibilityFinding(BaseModel):
    """Single deterministic compatibility, conflict, or missing-accessory finding."""

    model_config = ConfigDict(strict=True, frozen=True)

    rule_id: str
    domain: CompatibilityDomain
    severity: CompatibilitySeverity
    message: str
    recommendation: str


class _CompiledRule:
    __slots__ = (
        "domain",
        "exclude_terms",
        "message",
        "recommendation",
        "rule_id",
        "severity",
        "trigger_groups",
    )

    def __init__(
        self,
        *,
        rule_id: str,
        domain: CompatibilityDomain,
        severity: CompatibilitySeverity,
        trigger_groups: tuple[tuple[str, ...], ...],
        exclude_terms: tuple[str, ...],
        message: str,
        recommendation: str,
    ) -> None:
        self.rule_id = rule_id
        self.domain = domain
        self.severity = severity
        self.trigger_groups = trigger_groups
        self.exclude_terms = exclude_terms
        self.message = message
        self.recommendation = recommendation


@lru_cache(maxsize=16)
def _load_compiled_rules(locale: str, locales_dir_str: str) -> tuple[_CompiledRule, ...]:
    base = Path(locales_dir_str) if locales_dir_str else get_settings().locales_dir
    path = base / locale.strip().lower() / "compatibility_rules.yaml"
    if not path.is_file():
        path = base / "en" / "compatibility_rules.yaml"
    if not path.is_file():
        return ()

    raw: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    compiled: list[_CompiledRule] = []
    for item in raw.get("rules", []):
        if not isinstance(item, dict):
            continue
        groups = tuple(
            tuple(normalize_text(str(term)) for term in grp if str(term).strip())
            for grp in item.get("trigger_all_groups", [])
            if isinstance(grp, list) and grp
        )
        excludes = tuple(
            normalize_text(str(term))
            for term in item.get("exclude_if_any", [])
            if str(term).strip()
        )
        if not groups:
            continue
        compiled.append(
            _CompiledRule(
                rule_id=str(item["rule_id"]),
                domain=item["domain"],
                severity=item["severity"],
                trigger_groups=groups,
                exclude_terms=excludes,
                message=str(item["message"]),
                recommendation=str(item["recommendation"]),
            )
        )
    return tuple(compiled)


def check_compatibility(
    texts: Sequence[str],
    *,
    locale: str = "en",
    user_constraints: Sequence[str] = (),
    locales_dir: Path | None = None,
) -> list[CompatibilityFinding]:
    """Evaluate product/cart texts + user constraints against declarative compatibility rules."""
    combined_parts = [normalize_text(t) for t in texts if t and t.strip()]
    combined_parts.extend(normalize_text(c) for c in user_constraints if c and c.strip())
    if not combined_parts:
        return []

    haystack = " ".join(combined_parts)
    rules = _load_compiled_rules(locale, str(locales_dir) if locales_dir else "")
    findings: list[CompatibilityFinding] = []

    for rule in rules:
        if rule.exclude_terms and any(ex in haystack for ex in rule.exclude_terms):
            continue
        if all(any(term in haystack for term in grp) for grp in rule.trigger_groups):
            findings.append(
                CompatibilityFinding(
                    rule_id=rule.rule_id,
                    domain=rule.domain,
                    severity=rule.severity,
                    message=rule.message,
                    recommendation=rule.recommendation,
                )
            )
    return findings
