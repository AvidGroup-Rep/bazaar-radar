# Contributing to Bazaar Radar

Bazaar Radar is an Apache-2.0 Open-Core project. You can extend it with new languages, data sources, or marketplace integrations **without forking core**.

## Adding a New Locale Pack (No Python Code Required)

See [`docs/i18n/ADD_NEW_LOCALE.md`](docs/i18n/ADD_NEW_LOCALE.md). Every locale pack under `locales/<lang>/` contains 5 schema-validated files (`messages.yaml`, `synonyms.json`, `currency_rules.yaml`, `slop_patterns.yaml`, `category_specs.yaml`).

## Adding a Plugin via Python Entry Points

Implement any of the 5 `typing.Protocol` interfaces in `src/bazaar_radar/ports/`:
- `ISourceProvider` (research sources)
- `ICatalogProvider` (marketplace search & checkout links)
- `IGeoSlaProvider` (delivery SLA estimation)
- `ILlmRouter` (optional LLM synthesis)
- `ICompactMemoryStore` (storage backend)

Expose your plugin in your external package's `pyproject.toml`:

```toml
[project.entry-points."bazaar_radar.plugins"]
my_marketplace = "my_package.plugin:create_catalog_provider"
```

## Mandatory Quality Gates

Before opening a PR, all checks must exit `0`:

```bash
uv run ruff check .
uv run mypy --strict src tests
uv run bandit -r src -q
uv run pytest -q
```
