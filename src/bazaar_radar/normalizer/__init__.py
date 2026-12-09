"""Multilingual query normalization and deterministic currency parsing."""

from __future__ import annotations

from bazaar_radar.normalizer.compatibility import CompatibilityFinding, check_compatibility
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
    EntityPairVerdict,
    EntitySignature,
    compare_entities,
    extract_entity_signature,
)
from bazaar_radar.normalizer.gs1 import (
    Gs1DigitalLink,
    GtinValidationResult,
    parse_gs1_digital_link,
    validate_gtin,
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
    "CompatibilityFinding",
    "EntityMatchResult",
    "EntityPairVerdict",
    "EntitySignature",
    "Gs1DigitalLink",
    "GtinValidationResult",
    "LocalePack",
    "NormalizedMoney",
    "NormalizedQuery",
    "build_canonical_cache_key",
    "check_compatibility",
    "clear_locale_overlays",
    "compare_entities",
    "extract_entity_signature",
    "get_locale_overlay_version",
    "list_available_locales",
    "load_locale",
    "normalize_query",
    "normalize_text",
    "parse_gs1_digital_link",
    "parse_money",
    "register_locale_overlay",
    "resolve_category_spec",
    "validate_gtin",
]
