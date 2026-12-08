# Adding a New Locale Pack to Bazaar Radar

Bazaar Radar keeps its Python core 100% language-agnostic. Adding a new language (e.g. `ar` or `tr`) requires **zero Python code changes**:

1. Create `locales/<lang>/` with the 5 mandatory files:
   - `messages.yaml` — localized CLI/API/linter strings + `direction` (`ltr` or `rtl`)
   - `synonyms.json` — colloquial-to-canonical commerce term mappings
   - `currency_rules.yaml` — currency aliases, multipliers, decimal/thousands separators, `default_currency`, `rial_to_toman_divisor: 10`
   - `slop_patterns.yaml` — promotional phrases, boilerplate regexes, caveat signals
   - `category_specs.yaml` — required specs, vague terms, and expected price bands
2. Validate your pack against `locales/_schema/`:
   ```bash
   uv run pytest tests/unit/test_locale_packs.py -q
   ```
3. Add a localized guide under `docs/i18n/<lang>/README.md` and link it from `README.md`.
