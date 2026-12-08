"""Schema-validated, LRU-cached multilingual locale pack loader."""

from __future__ import annotations

import json
from dataclasses import dataclass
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


@lru_cache(maxsize=16)
def _load_locale_cached(locale: str, locales_dir_str: str) -> LocalePack:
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
                    detail=f"{locale}/{filename} failed schema validation: {exc.message}",
                    next_step=(
                        "Run `pytest tests/unit/test_locale_packs.py` "
                        "and fix the reported field."
                    ),
                )
            ) from exc
        loaded[filename] = data

    messages_doc = loaded["messages.yaml"]
    return LocalePack(
        locale=locale,
        direction=str(messages_doc["direction"]),
        messages={str(k): str(v) for k, v in messages_doc["messages"].items()},
        synonyms={str(k): str(v) for k, v in loaded["synonyms.json"]["synonyms"].items()},
        currency_rules=loaded["currency_rules.yaml"],
        slop_patterns=loaded["slop_patterns.yaml"],
        category_specs=loaded["category_specs.yaml"]["categories"],
    )


def load_locale(locale: str, locales_dir: Path | None = None) -> LocalePack:
    """Load and cache a schema-validated LocalePack."""
    root = (locales_dir or get_settings().locales_dir).resolve()
    return _load_locale_cached(locale.strip().lower(), str(root))
