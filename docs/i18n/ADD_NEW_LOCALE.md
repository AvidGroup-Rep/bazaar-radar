# Adding a New Locale Pack to Bazaar Radar

Bazaar Radar keeps its Python core 100% language-agnostic. Adding a new language (e.g. `ar`, `tr`, `ru`, `hi`, `es`, `pt-BR`, `id`, `zh-CN`, `de`, `fr`) requires **zero Python code changes**:

1. Create `locales/<lang>/` with the **5 required files** validated against `locales/_schema/`:
   - `messages.yaml` — localized CLI/API/linter strings + `direction` (`ltr` or `rtl`)
   - `synonyms.json` — colloquial-to-canonical commerce term mappings
   - `currency_rules.yaml` — currency aliases, multipliers, decimal/thousands separators, `default_currency`, `rial_to_toman_divisor: 10`
   - `slop_patterns.yaml` — promotional phrases, boilerplate regexes, caveat signals
   - `category_specs.yaml` — base category archetypes (`required_specs`, `vague_terms`, `expected_price_band`)
2. Optionally add **3 rich knowledge files** (loaded automatically when present):
   - `brand_aliases.json` — localized brand spelling variants -> canonical brand slug (used by `CanonicalEntityMatcher` in `O(n)`)
   - `category_taxonomy.json` — hierarchical category tree mapping leaf slugs -> `(name, parent, archetype)` resolved in `O(1)` via `resolve_category_spec()`
   - `compatibility_rules.yaml` — declarative electronics and skincare compatibility/conflict rules used by `bazaar_check_compatibility`
3. **Private / Enterprise Overlays (Open-Core Pattern):**
   If your marketplace has thousands of proprietary categories or private brand dictionaries, keep them in a separate private plugin and merge them at runtime with zero edits to core:
   ```python
   from bazaar_radar.normalizer import register_locale_overlay

   register_locale_overlay(
       "fa",
       brand_aliases={"برند-اختصاصی": "my_brand"},
       category_taxonomy={"leaf-slug": {"name": "دسته اختصاصی", "parent": "root", "archetype": "smartphone"}},
   )
   ```
4. Validate your pack against `locales/_schema/`:
   ```bash
   uv run pytest tests/unit/test_locale_packs.py -q
   ```
5. Add or update `docs/i18n/<lang>/README.md` and link it from `README.md`.
