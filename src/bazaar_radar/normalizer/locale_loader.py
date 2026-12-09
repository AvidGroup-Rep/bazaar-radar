"""Schema-validated, LRU-cached multilingual locale pack loader with Open-Core overlays."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

import jsonschema
import yaml

from bazaar_radar.config import get_settings
from bazaar_radar.errors import BazaarRadarError, make_problem

_LOCALE_SCHEMA_MAP: tuple[tuple[str, str], ...] = (
    ("messages.yaml", "messages.schema.json"),
    ("synonyms.json", "synonyms.schema.json"),
    ("currency_rules.yaml", "currency_rules.schema.json"),
    ("slop_patterns.yaml", "slop_patterns.schema.json"),
    ("category_specs.yaml", "category_specs.schema.json"),
)

_OPTIONAL_LOCALE_SCHEMA_MAP: tuple[tuple[str, str], ...] = (
    ("brand_aliases.json", "brand_aliases.schema.json"),
    ("category_taxonomy.json", "category_taxonomy.schema.json"),
)

# Runtime overlays registered by external / private knowledge plugins (Open-Core extension point)
_LOCALE_OVERLAYS: dict[str, dict[str, dict[str, Any]]] = {}
_OVERLAY_VERSION: int = 0


@dataclass(frozen=True)
class LocalePack:
    """Validated in-memory representation of a locale pack."""

    locale: str
    direction: str
    messages: dict[str, str]
    synonyms: dict[str, str]
    currency_rules: dict[str, Any]
    slop_patterns: dict[str, Any]
    category_specs: dict[str, Any]
    brand_aliases: dict[str, str] = field(default_factory=dict)
    category_taxonomy: dict[str, dict[str, Any]] = field(default_factory=dict)
    category_name_to_slug: dict[str, str] = field(default_factory=dict)


def get_locale_overlay_version() -> int:
    """Return monotonically increasing version counter for registered locale overlays."""
    return _OVERLAY_VERSION


def register_locale_overlay(
    locale: str,
    *,
    synonyms: dict[str, str] | None = None,
    brand_aliases: dict[str, str] | None = None,
    category_specs: dict[str, Any] | None = None,
    category_taxonomy: dict[str, dict[str, Any]] | None = None,
) -> int:
    """Merge an external or private knowledge overlay into a locale pack at runtime.

    Keeps the public Open-Core repository clean while allowing private marketplace plugins
    to register thousands of proprietary categories or brand mappings with zero core edits.
    """
    global _OVERLAY_VERSION
    loc = locale.strip().lower()
    bucket = _LOCALE_OVERLAYS.setdefault(
        loc,
        {"synonyms": {}, "brand_aliases": {}, "category_specs": {}, "category_taxonomy": {}},
    )
    if synonyms:
        bucket["synonyms"].update(synonyms)
    if brand_aliases:
        bucket["brand_aliases"].update(brand_aliases)
    if category_specs:
        bucket["category_specs"].update(category_specs)
    if category_taxonomy:
        bucket["category_taxonomy"].update(category_taxonomy)
    _OVERLAY_VERSION += 1
    _load_locale_cached.cache_clear()
    return _OVERLAY_VERSION


def clear_locale_overlays(locale: str | None = None) -> int:
    """Clear registered runtime locale overlays (primarily for tests or hot reload)."""
    global _OVERLAY_VERSION
    if locale is None:
        _LOCALE_OVERLAYS.clear()
    else:
        _LOCALE_OVERLAYS.pop(locale.strip().lower(), None)
    _OVERLAY_VERSION += 1
    _load_locale_cached.cache_clear()
    return _OVERLAY_VERSION


def _read_structured_file(path: Path) -> dict[str, Any]:
    raw = path.read_text(encoding="utf-8")
    data: Any = json.loads(raw) if path.suffix == ".json" else yaml.safe_load(raw)
    if not isinstance(data, dict):
        raise BazaarRadarError(
            make_problem(
                error_code="invalid_locale_file",
                title="Invalid locale file format",
                status=500,
                detail=f"Expected a mapping in {path.name}.",
                next_step="Fix the locale file structure to match locales/_schema/.",
            )
        )
    return data


def list_available_locales(locales_dir: Path | None = None) -> tuple[str, ...]:
    """Return sorted locale codes available under locales/."""
    root = locales_dir or get_settings().locales_dir
    if not root.is_dir():
        return ()
    return tuple(
        sorted(p.name for p in root.iterdir() if p.is_dir() and not p.name.startswith("_"))
    )


def _validate_locale_file(
    locale: str, file_path: Path, schema_path: Path
) -> dict[str, Any]:
    data = _read_structured_file(file_path)
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    try:
        jsonschema.validate(instance=data, schema=schema)
    except jsonschema.ValidationError as exc:
        raise BazaarRadarError(
            make_problem(
                error_code="locale_schema_violation",
                title="Locale schema validation failed",
                status=500,
                detail=f"{locale}/{file_path.name} failed schema validation: {exc.message}",
                next_step=(
                    "Run `pytest tests/unit/test_locale_packs.py` "
                    "and fix the reported field."
                ),
            )
        ) from exc
    return data


@lru_cache(maxsize=32)
def _load_locale_cached(
    locale: str, locales_dir_str: str, overlay_version: int
) -> LocalePack:
    _ = overlay_version
    root = Path(locales_dir_str)
    locale_dir = root / locale
    schema_dir = root / "_schema"

    if not locale_dir.is_dir():
        available = ", ".join(list_available_locales(root)) or "none"
        raise BazaarRadarError(
            make_problem(
                error_code="unsupported_locale",
                title="Unsupported locale",
                status=400,
                detail=f"Locale '{locale}' not found under {root}. Available: {available}.",
                next_step=(
                    f"Pass one of the supported locales ({available}) "
                    f"or add locales/{locale}/."
                ),
            )
        )

    loaded: dict[str, dict[str, Any]] = {}
    for filename, schema_name in _LOCALE_SCHEMA_MAP:
        file_path = locale_dir / filename
        schema_path = schema_dir / schema_name
        if not file_path.is_file():
            raise BazaarRadarError(
                make_problem(
                    error_code="missing_locale_file",
                    title="Incomplete locale pack",
                    status=500,
                    detail=f"Missing required file '{filename}' for locale '{locale}'.",
                    next_step=f"Create {file_path} matching {schema_path.name}.",
                )
            )
        loaded[filename] = _validate_locale_file(locale, file_path, schema_path)

    for filename, schema_name in _OPTIONAL_LOCALE_SCHEMA_MAP:
        file_path = locale_dir / filename
        schema_path = schema_dir / schema_name
        if file_path.is_file() and schema_path.is_file():
            loaded[filename] = _validate_locale_file(locale, file_path, schema_path)

    synonyms: dict[str, str] = {
        str(k): str(v) for k, v in loaded["synonyms.json"]["synonyms"].items()
    }
    category_specs: dict[str, Any] = dict(loaded["category_specs.yaml"]["categories"])
    brand_aliases: dict[str, str] = (
        {str(k): str(v) for k, v in loaded["brand_aliases.json"]["aliases"].items()}
        if "brand_aliases.json" in loaded
        else {}
    )
    category_taxonomy: dict[str, dict[str, Any]] = (
        {
            str(k).strip().lower(): dict(v)
            for k, v in loaded["category_taxonomy.json"]["categories"].items()
        }
        if "category_taxonomy.json" in loaded
        else {}
    )

    overlay = _LOCALE_OVERLAYS.get(locale)
    if overlay:
        synonyms.update(overlay["synonyms"])
        brand_aliases.update(overlay["brand_aliases"])
        category_specs.update(overlay["category_specs"])
        for slug, meta in overlay["category_taxonomy"].items():
            category_taxonomy[str(slug).strip().lower()] = dict(meta)

    name_to_slug: dict[str, str] = {}
    for slug, meta in category_taxonomy.items():
        name_val = str(meta.get("name", "")).strip().lower()
        if name_val and name_val not in name_to_slug:
            name_to_slug[name_val] = slug

    messages_doc = loaded["messages.yaml"]
    return LocalePack(
        locale=locale,
        direction=str(messages_doc["direction"]),
        messages={str(k): str(v) for k, v in messages_doc["messages"].items()},
        synonyms=synonyms,
        currency_rules=loaded["currency_rules.yaml"],
        slop_patterns=loaded["slop_patterns.yaml"],
        category_specs=category_specs,
        brand_aliases=brand_aliases,
        category_taxonomy=category_taxonomy,
        category_name_to_slug=name_to_slug,
    )


def resolve_category_spec(
    pack: LocalePack, category: str
) -> tuple[str, dict[str, Any]] | None:
    """Resolve a category slug or localized name to its archetype spec in O(1).

    Resolution order:
    1. Direct match in `pack.category_specs` (exact override or base archetype).
    2. Lookup in `pack.category_taxonomy` (by slug or localized name) -> its `archetype`.
    3. Walk `parent` chain in `pack.category_taxonomy` (cycle-safe, max depth 16).
    """
    raw = category.strip().lower()
    if not raw:
        return None

    direct = pack.category_specs.get(raw)
    if direct is not None:
        return raw, direct

    underscored = raw.replace("-", "_").replace(" ", "_")
    if underscored in pack.category_specs:
        return underscored, pack.category_specs[underscored]

    slug = raw if raw in pack.category_taxonomy else pack.category_name_to_slug.get(raw)
    if slug is None:
        return None

    seen: set[str] = set()
    cur: str | None = slug
    for _ in range(16):
        if cur is None or cur in seen:
            break
        seen.add(cur)
        if cur in pack.category_specs:
            return cur, pack.category_specs[cur]
        node = pack.category_taxonomy.get(cur)
        if node is None:
            break
        arch = str(node.get("archetype", "")).strip().lower()
        if arch and arch in pack.category_specs:
            return arch, pack.category_specs[arch]
        parent = node.get("parent")
        cur = str(parent).strip().lower() if parent else None
    return None


def load_locale(locale: str, locales_dir: Path | None = None) -> LocalePack:
    """Load and cache a schema-validated LocalePack (including any registered overlays)."""
    root = (locales_dir or get_settings().locales_dir).resolve()
    return _load_locale_cached(locale.strip().lower(), str(root), _OVERLAY_VERSION)
