# Customizing & Evolving Bazaar Radar Datasets

Bazaar Radar's accuracy comes from **8 plain-text, schema-validated dataset files** under `locales/<lang>/`—not hardcoded Python rules. Whether you run a niche WooCommerce store, manage a multi-vendor catalog, or build an AI shopping assistant for a new region, **you can edit and expand these datasets to directly improve normalization, feed linting, brand matching, and fake-review filtering**—with zero changes to Python code.

> [!TIP]
> **Two ways to customize datasets:**
> 1. **Direct edit (`locales/<lang>/`):** Best for self-hosted setups or contributing improvements back to the community.
> 2. **Runtime overlay (`register_locale_overlay`):** Best for private store catalogs or proprietary taxonomies—keeps your custom data separate so upgrading `bazaar-radar` never causes merge conflicts.

---

## 1. Which Dataset Controls What?

| Dataset File | Required? | What Updating It Improves |
| :--- | :---: | :--- |
| `synonyms.json` | Yes | Maps shopper slang, typos, and regional terms to canonical tokens (improves query understanding and cache hit rates). |
| `category_specs.yaml` | Yes | Defines required technical specs, vague marketing phrases, and expected price bands per category (controls Feed Linter precision). |
| `slop_patterns.yaml` | Yes | Lists advertorial clichés, delivery-only review fluff, and defect/counterfeit warning phrases (improves Anti-Slop & review pre-filtering). |
| `currency_rules.yaml` | Yes | Controls currency words, shorthand multipliers, and decimal/thousands separators (improves exact `Decimal` price extraction). |
| `messages.yaml` | Yes | Localized CLI, Web Linter UI, and error messages (`ltr` or `rtl`). |
| `brand_aliases.json` | Optional | Maps multilingual brand names and common misspellings to one canonical slug (improves cross-site product merging in `CanonicalEntityMatcher`). |
| `category_taxonomy.json` | Optional | Maps hundreds or thousands of leaf category slugs to base archetypes in `category_specs.yaml` in `O(1)` without repeating rules. |
| `compatibility_rules.yaml` | Optional | Declarative electronics (`PD/PPS/E-Marker`, missing adapter) and skincare (`Retinol + AHA/BHA`, comedogenic/fragrance) conflict rules evaluated in `< 0.05 ms` by `check_compatibility()` and `bazaar_check_compatibility`. |

---

## 2. Adding or Tuning Categories (`category_specs.yaml` & `category_taxonomy.json`)

If your store sells niche products (for example, specialty coffee, auto brake pads, or skincare), add a category block to `locales/<lang>/category_specs.yaml`:

```yaml
categories:
  specialty_coffee:
    required_specs:
      - key: weight_g
        type: number
        unit: g
      - key: roast_level
        type: enum
        allowed_values: ["light", "medium", "dark"]
    vague_terms:
      - phrase: "premium roast"
        requires_spec: roast_level
      - phrase: "family pack"
        requires_spec: weight_g
    expected_price_band:
      currency: USD
      min: 800
      max: 15000
```

### Scaling to Hundreds or Thousands of Sub-Categories (Archetype Inheritance)
Do not duplicate specs for every leaf category. Instead, define ~30–60 clean archetypes in `category_specs.yaml` and map all your leaf slugs in `locales/<lang>/category_taxonomy.json`:

```json
{
  "locale": "en",
  "version": "1.0.0",
  "roots": ["food-grocery"],
  "categories": {
    "ethiopian-single-origin-beans": {
      "name": "Ethiopian Single-Origin Beans",
      "parent": "food-grocery",
      "archetype": "specialty_coffee"
    }
  }
}
```

When the Feed Linter sees `"ethiopian-single-origin-beans"` (or its display name), `resolve_category_spec()` resolves it to `specialty_coffee` in `O(1)` and automatically enforces `weight_g`, `roast_level`, vague-claim warnings, and price bands.

---

## 3. Expanding Shopper Synonyms (`synonyms.json`)

Add colloquial words your customers actually type into search bars:

```json
{
  "locale": "en",
  "version": "1.1.0",
  "synonyms": {
    "fast charge": "fast_charging",
    "gan brick": "gan_charger",
    "type c": "usb_c",
    "open box": "open_box",
    "knockoff": "counterfeit"
  }
}
```

- All synonyms compile into a single `O(n)` Aho-Corasick automaton—even **500+ entries** run in under `1 ms`.
- Adding synonyms also improves `build_canonical_cache_key()`, collapsing equivalent queries onto the same cache key.

---

## 4. Adding Brand Aliases & Typos (`brand_aliases.json`)

Merchants often spell the same brand in multiple ways (`"TP-Link"`, `"tp link"`, `"tplink"`). Add them to `locales/<lang>/brand_aliases.json`:

```json
{
  "locale": "en",
  "version": "1.0.0",
  "aliases": {
    "tp-link": "tp_link",
    "tplink": "tp_link",
    "la roche-posay": "la_roche_posay",
    "laroche posay": "la_roche_posay"
  }
}
```

`extract_entity_signature()` and `CanonicalEntityMatcher` automatically load `brand_aliases.json` so identical products from different stores merge cleanly without calling an LLM.

---

## 5. Tuning Anti-Slop & Fake-Review Signals (`slop_patterns.yaml`)

Keep `slop_patterns.yaml` tuned to the spam patterns you actually see in your market:
- **`promotional_phrases`**: Repeated advertorial hype and empty delivery-only reviews (e.g., *"arrived fast haven't tested yet"*).
- **`boilerplate_regexes`**: Regular expressions matching sponsored SEO templates or affiliate call-to-action blocks.
- **`caveat_signals`**: High-value buyer complaint signals (e.g., *"overheats"*, *"counterfeit"*, *"expired"*, *"broken seal"*) that Bazaar Radar preserves when summarizing real trade-offs.

---

## 6. Extending Currency Shorthand (`currency_rules.yaml`)

Add regional price abbreviations or multipliers under `unit_aliases` and `multipliers` in `locales/<lang>/currency_rules.yaml` (validated strictly against `locales/_schema/currency_rules.schema.json`).

---

## 7. Keeping Private Store Datasets Separate (Runtime Overlays)

If you want to keep your store's taxonomy, internal brands, or niche slang **private** (outside the public repo), register them at startup via `register_locale_overlay()`:

```python
from bazaar_radar.normalizer import register_locale_overlay

register_locale_overlay(
    "en",
    synonyms={"cold brew kit": "coffee_maker"},
    brand_aliases={"my store brand": "my_store_brand"},
    category_taxonomy={
        "pour-over-drippers": {
            "name": "Pour-Over Drippers",
            "parent": "home-and-kitchen",
            "archetype": "small_kitchen_appliance",
        }
    },
)
```

All Aho-Corasick caches, entity matchers, and Feed Linter rules automatically refresh on registration.

---

## 8. Automatic Dataset Evolution (Self-Learning Loop)

Bazaar Radar can also evolve datasets organically from live traffic without manual edits:
- **Synonym Promotion (`Quorum >= 5`):** `SleepTimeConsolidator` promotes new colloquial synonyms only after at least **5 distinct hashed sessions** confirm the same mapping (blocking single-actor poisoning).
- **Live Category Price Medians (`LogQuantileSketch`):** Streaming `price_observed` events update a `~2 KB` DDSketch per category so 10x price-outlier thresholds adapt automatically to inflation and seasonal shifts.
- **Unbounded Growth When Needed:** Pass `StorageLimits.unlimited()` to `SqliteCompactMemoryStore` (or `auto_grow=True` on `CompactSlotFilter`) if your learning datasets should grow freely over time.

---

## 9. Validate Your Changes in 2 Seconds

After editing any file under `locales/<lang>/`, run the built-in schema and latency validation suite:

```bash
uv run pytest tests/unit/test_locale_packs.py tests/unit/test_fa_knowledge_pack.py -v
```
