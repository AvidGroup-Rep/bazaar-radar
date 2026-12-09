"""Multilingual query normalization and deterministic currency parsing."""

from __future__ import annotations

from bazaar_radar.normalizer.currency import NormalizedMoney, parse_money
from bazaar_radar.normalizer.engine import (
    NormalizedQuery,
    build_canonical_cache_key,
    normalize_query,
    normalize_text,
)
from bazaar_radar.normalizer.entity_matcher import (
    CanonicalEntityMatcher,
    EntityMatchResult,
    EntitySignature,
    extract_entity_signature,
)
from bazaar_radar.normalizer.locale_loader import (
    LocalePack,
    clear_locale_overlays,
    get_locale_overlay_version,
    list_available_locales,
    load_locale,
    register_locale_overlay,
    resolve_category_spec,
)

__all__ = [
    "CanonicalEntityMatcher",
    "EntityMatchResult",
    "EntitySignature",
    "LocalePack",
    "NormalizedMoney",
    "NormalizedQuery",
    "build_canonical_cache_key",
    "clear_locale_overlays",
    "extract_entity_signature",
    "get_locale_overlay_version",
    "list_available_locales",
    "load_locale",
    "normalize_query",
    "normalize_text",
    "parse_money",
    "register_locale_overlay",
    "resolve_category_spec",
]
