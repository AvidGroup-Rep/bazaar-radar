---
trigger: model_decision
description: Apply when creating, editing, or validating multilingual locale packs under locales/ or docs/i18n/.
---

# Locale Pack & Multilingual Standards

1. **Language-Agnostic Core:** Hardcoded English or Persian commerce synonyms, currency words, or slop phrases are forbidden inside `src/bazaar_radar/`. All locale-specific rules live exclusively under `locales/<lang>/`.
2. **Mandatory 5-File Pack Structure:** Every locale under `locales/<lang>/` (starting with `en` and `fa`) must contain:
   - `messages.yaml` (localized CLI/API/linter user-facing strings)
   - `synonyms.json` (colloquial-to-canonical commerce term mappings)
   - `currency_rules.yaml` (units, multipliers, conversion divisors, default currency)
   - `slop_patterns.yaml` (advertorial / promotional boilerplate markers)
   - `category_specs.yaml` (required numeric/enum specs and vague terms per product category)
3. **Schema Validation:** Every locale pack must validate cleanly against JSON Schemas in `locales/_schema/` via `pytest tests/unit/test_locale_packs.py`.
4. **Multilingual Documentation:** Keep `README.md` (English) and `README.fa.md` (Persian RTL) synchronized whenever CLI commands, MCP tools, or public APIs change.
