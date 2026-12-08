"""Schema validation and completeness tests for all multilingual locale packs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import jsonschema
import pytest
import yaml

from bazaar_radar.config import get_settings
from bazaar_radar.errors import BazaarRadarError, make_problem
from bazaar_radar.plugins import discover_plugins

REPO_ROOT = Path(__file__).resolve().parents[2]
LOCALES_DIR = REPO_ROOT / "locales"
SCHEMAS_DIR = LOCALES_DIR / "_schema"

LOCALE_FILES: list[tuple[str, str]] = [
    ("messages.yaml", "messages.schema.json"),
    ("synonyms.json", "synonyms.schema.json"),
    ("currency_rules.yaml", "currency_rules.schema.json"),
    ("slop_patterns.yaml", "slop_patterns.schema.json"),
    ("category_specs.yaml", "category_specs.schema.json"),
]


def _load_data(path: Path) -> Any:
    raw = path.read_text(encoding="utf-8")
    if path.suffix == ".json":
        return json.loads(raw)
    return yaml.safe_load(raw)


@pytest.mark.parametrize("locale", ["en", "fa"])
@pytest.mark.parametrize(("filename", "schema_name"), LOCALE_FILES)
def test_locale_file_matches_schema(locale: str, filename: str, schema_name: str) -> None:
    data_path = LOCALES_DIR / locale / filename
    schema_path = SCHEMAS_DIR / schema_name

    assert data_path.is_file(), f"Missing locale file: {data_path}"
    assert schema_path.is_file(), f"Missing schema file: {schema_path}"

    data = _load_data(data_path)
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    jsonschema.validate(instance=data, schema=schema)
    assert data["locale"] == locale


def test_foundation_config_errors_and_plugins() -> None:
    settings = get_settings()
    assert settings.ephemeral_ttl_hours == 48
    assert settings.slop_max_rows == 500_000

    problem = make_problem(
        error_code="invalid_locale",
        title="Unsupported locale",
        status=400,
        detail="Locale 'xx' is not available.",
        next_step="Use 'en' or 'fa', or add locales/xx/.",
    )
    err = BazaarRadarError(problem)
    assert err.problem.status == 400
    assert "invalid_locale" in err.problem.type

    registry = discover_plugins()
    assert isinstance(registry.loaded, dict)
    assert isinstance(registry.errors, dict)
