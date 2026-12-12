# Merchant Feed Linter Guide (`Google UCP + OpenAI/Stripe ACP 2026`)

The Bazaar Radar linter catches catalog bugs before they reach shoppers or cause merchant feed rejections in **Google Merchant Center (UCP)** or **ChatGPT Shopping (OpenAI/Stripe ACP)**.

## CLI Usage

```bash
# Default Google UCP / locale-pack check
uvx bazaar-radar lint feed.json --lang en --spec ucp

# OpenAI/Stripe ACP 2026 check only
uvx bazaar-radar lint feed.json --lang en --spec acp

# Dual check (Google UCP + OpenAI ACP) with CI exit code 2 on errors
uvx bazaar-radar lint feed.json --lang en --spec both --fail-on-error

# Also verify live destination pages (JSON-LD + Microdata + OpenGraph) & OpenFacts GTIN registry
uvx bazaar-radar lint feed.json --lang en --spec both --check-destination --check-open-facts
```

## What It Checks

### 1. Google UCP & Core Catalog Integrity (`spec="ucp"` or `"both"`)
- **`CURRENCY_SCALE_MISMATCH_10X` / `100X`:** Flags prices ~10x off (Rial/Toman) or ~100x off (dollars/cents) from the category median.
- **`MISSING_REQUIRED_SPEC` & `VAGUE_CLAIM_WITHOUT_SPEC`:** Catches missing technical fields (e.g. `"fast charge"` without `wattage_w`).
- **`STALE_PRICE_OBSERVATION` & `EXPIRED_PRICE_VALID_UNTIL`:** Enforces price freshness TTLs and Google 2026 `Offer.priceValidUntil` rules.
- **Live Destination & Barcode Check (`--check-destination`, `--check-open-facts`):** Fetches product pages over a shared `HTTP/2` pool (`400 KB` stream cap, Singleflight variant dedup, `0.00 ms` cooldown on `429`/CAPTCHA), extracts `JSON-LD` + HTML `Microdata` + `OpenGraph` + `additionalProperty` (`0.15 ms/page`), catches price, stock, `brand`, `product_highlight`, and numeric spec conflicts (`DESTINATION_SPEC_MISMATCH`), reports dead links (`DESTINATION_HTTP_ERROR`), and optionally cross-checks GTIN brands against Open Beauty/Food/Products Facts (`OPEN_FACTS_BRAND_MISMATCH`).

### 2. OpenAI/Stripe ACP 2026 Rules (`spec="acp"` or `"both"`)
- **`ACP_TITLE_TOO_LONG`:** Rejects titles over 150 characters.
- **`ACP_PLACEHOLDER_VALUE`:** Rejects `"N/A"`, `"Unknown"`, `"Null"`, or `"-"` in `brand` or `seller_name`.
- **`ACP_MISSING_REQUIRED_FIELD`:** Verifies absolute `url`, `image_url`, `brand`, `seller_name`, and valid `availability` enum.
- **`ACP_INVALID_GTIN`:** Runs official **GS1 Modulo-10** check-digit validation on `gtin` (or warns when both `gtin` and `mpn` are missing).
- **`ACP_INVALID_VARIANT_STRUCTURE`:** When `listing_has_variations` is `true`, enforces a distinct `group_id` and valid non-empty `variant_dict`.
- **ACP Exporter:** Call `export_acp_feed_record(item)` in Python to emit clean ACP JSONL rows with null optional fields omitted.

### 3. Streaming Ingestion & Crawl-Cost Guards (For Marketplaces)
- **`lint_single_offer()` (`< 0.05 ms`):** Single-offer streaming quarantine gate for high-volume crawlers.
- **`DomainLayoutDriftGuard`:** Halts crawling a domain automatically if error or extreme-price rates spike across the last 50 pages.
- **`compute_adaptive_recrawl_hours()` (`AIMD`):** Halves recrawl intervals when prices move; backs off by `1.5x` when prices stay flat.

### 4. WooCommerce Plugin (`v0.6.0`) — Zero Storefront Slowdown
Install `bazaar-radar-woocommerce.zip` (`~15 KB`) from GitHub Releases to expose:
- `GET /wp-json/bazaar-radar/v1/acp-feed`: Paginated (`per_page <= 50`) OpenAI ACP feed backed by a **5-minute WordPress Transient cache + `ETag/304`** (0 DB queries on repeated polls; zero frontend impact), including `brand`, `gtin`/`mpn`, `image_url`, `unit_pricing_measure`, and `listing_has_variations`.
- `GET /llms.txt` & opt-in `robots.txt` AI Crawler Governance: 6-hour Transient-cached `/llms.txt` with `ETag/304` and customizable policy links.
- **1-Click Admin Health & SEO/GEO Audit:** Checks 10x/100x prices, missing attributes/brand/GTIN, ACP titles > 150 chars, store GEO Score (`0–100`), title cannibalization pairs, OOS equity, and unit-price readiness — with direct product edit links.
