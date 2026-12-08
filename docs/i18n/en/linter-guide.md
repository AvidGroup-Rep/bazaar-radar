# Merchant Feed Linter Guide (`en`)

## Rules Checked

1. **`CURRENCY_SCALE_MISMATCH_10X` (error):** Flags items priced ~0.1x or ~10x off their category median (when category has `>= 5` items).
2. **`MISSING_REQUIRED_SPEC` (error):** Validates required numeric/enum attributes defined in `locales/<lang>/category_specs.yaml`.
3. **`VAGUE_CLAIM_WITHOUT_SPEC` (warning):** Penalizes vague marketing claims (e.g. `"fast charge"`) when the required numeric spec (`wattage_w`) is omitted.
4. **`STALE_PRICE_OBSERVATION` (warning):** Flags observations older than `max_price_age_hours` (default `24h`).
5. **JIT Destination Truth (`--check-destination` / `check_destination: true`):** Fetches live product URLs via `SafeFetcher` (`SSRFGuard` + `robots.txt`), parses `schema.org/Product` & `Offer` JSON-LD, and flags `DESTINATION_PRICE_DRIFT` and `OUT_OF_STOCK_MISMATCH`.

## CLI & REST API Usage

```bash
# Offline deterministic lint
uv run bazaar-radar lint tests/fixtures/sample_feed_en.json --lang en

# With JIT live destination JSON-LD verification
uv run bazaar-radar lint tests/fixtures/sample_feed_en.json --lang en --check-destination --json
```

```json
POST /api/v1/lint
{
  "locale": "en",
  "max_price_age_hours": 24,
  "check_destination": true,
  "items": [...]
}
```

See canonical output schema in [`docs/schemas/lint_report.schema.json`](../../schemas/lint_report.schema.json).
