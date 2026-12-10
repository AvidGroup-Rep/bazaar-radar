# E-Commerce SEO & GEO Guide (`v0.6.0`)

Online stores lose organic and AI-shopping traffic for predictable, mechanical reasons: a single `Disallow: /` line accidentally blocks `OAI-SearchBot`, filter URLs (`?sort=price&color=red&size=m`) burn 80% of crawl budget, two near-identical product listings split ranking signals, or an out-of-stock bestseller returns HTTP `404` and throws away years of backlinks.

Bazaar Radar's `seo` module (`src/bazaar_radar/seo/`) checks all of these **deterministically in under 0.5 ms** — with zero LLM API keys required.

---

## 1. CLI Quickstart (`bazaar-radar seo-audit`)

Run any combination of checks locally or in CI:

```bash
# Audit robots.txt, catalog/filter URLs, a product HTML page, and /llms.txt
uvx bazaar-radar seo-audit \
  --robots robots.txt \
  --urls urls.txt \
  --html product.html \
  --llms llms.txt

# Also verify that every link inside /llms.txt returns HTTP 2xx via SSRFGuard
uvx bazaar-radar seo-audit --llms llms.txt --check-llms-links
```

Every check runs offline unless you pass `--check-llms-links` (which uses `SafeFetcher` + `SSRFGuard` to verify live URLs safely).

---

## 2. What Each Check Covers

### A. AI Crawler Governance (`audit_robots_txt`, `recommend_robots_policy`)
Most stores either block every AI bot blindly (disappearing from ChatGPT Shopping and Perplexity) or leave everything wide open to model-training scrapers.

- **Shopping & search bots tracked:** `OAI-SearchBot`, `PerplexityBot`, `Googlebot`, `Bingbot`
- **Training-only scrapers tracked:** `GPTBot`, `CCBot`, `ClaudeBot`, `Google-Extended`
- `audit_robots_txt(robots_text)` tells you the exact effective rule for each bot and flags when a shopping search bot is accidentally blocked.
- `recommend_robots_policy(allow_search=True, allow_training=False)` generates a clean `robots.txt` block you can drop directly into your site or enable with one checkbox in the WooCommerce plugin.

### B. Faceted URL Bloat Guard (`audit_faceted_urls`)
Filter and sort parameters multiply indexable URLs exponentially.

- Flags crawl-trap query parameters (`sort`, `order`, `utm_*`, `fbclid`, `gclid`, `sessionid`, `page` combined with multi-filters).
- Flags deep multi-facet combinations (`>= 3` simultaneous filter parameters) that should carry `noindex, follow` or a canonical pointing to the parent category.

### C. Out-of-Stock (OOS) Equity Guard (`audit_oos_lifecycle`)
Deleting or hard-404ing temporarily out-of-stock products destroys accumulated backlink equity; conversely, leaving `schema.org/InStock` on an unavailable item gets your feed suspended.

- Flags high-value OOS pages returning `404` or `410` (recommends keeping HTTP `200` with `https://schema.org/OutOfStock` and alternative links, or `301` to the successor model if permanently discontinued).
- Flags **availability drift** where page JSON-LD says `InStock` while the merchant feed says `out_of_stock`.

### D. Product Cannibalization Detector (`detect_cannibalization`)
Reuses `Spec-Veto ER` and `MinHashLSH` to find competing product URLs targeting the same item — while **refusing** to merge genuinely distinct variants (`128 GB` vs `256 GB`, `30 ml` vs `50 ml`, `2-pack` vs `4-pack`). Recommends the canonical URL for each cluster.

### E. AI Citation Readiness Score (`score_page_geo_readiness`) & `/llms.txt`
Scores any product page from **0 to 100** based on signals AI answer engines actually extract:
- Concrete spec density in the first 100 words (numbers + units, not marketing fluff)
- Structured HTML spec table or bulleted `product_highlight` facts
- Valid `Product` / `ProductGroup` JSON-LD with `brand`, `gtin`/`sku`, `priceValidUntil`
- Explicit shipping and return policy signals (`hasMerchantReturnPolicy`, `shippingDetails`)

For `/llms.txt`:
- `generate_llms_txt(...)` builds a clean Markdown index pointing AI agents to `/.well-known/ucp`, `/acp-feed`, top categories, and store policies.
- `validate_llms_txt(...)` checks Markdown structure, heading hierarchy, and required sections.
- `check_llms_txt_links(...)` verifies all URLs asynchronously through `SSRFGuard` (usable in CI via `--check-llms-links`).

---

## 3. Using via MCP (`bazaar_audit_seo_geo`)

Any connected AI agent (Antigravity, Claude, Codex, Cursor) can call the read-only `bazaar_audit_seo_geo` MCP tool with any subset of:
- `robots_txt` (raw string)
- `urls` (list of storefront/filter URLs)
- `page_html` (raw product page HTML)
- `llms_txt` (raw `/llms.txt` content)
- `catalog_pages` (list of `CatalogPageInput` objects for cannibalization & OOS equity checks)

---

## 4. WordPress / WooCommerce Plugin (`v0.6.0`)

Install `packages/woocommerce-plugin/bazaar-radar-woocommerce.zip` to get these features directly inside WordPress with zero frontend slowdown:
- **6-hour Transient-cached `/llms.txt` + `ETag/304`** (customizable summary & shipping/returns policy links + 1-click cache flush).
- **Opt-in `robots.txt` AI Crawler Governance** (allows `OAI-SearchBot`, `PerplexityBot`, `Googlebot`; optionally blocks `GPTBot`, `CCBot`, `ClaudeBot`, `Google-Extended`).
- **1-Click Admin Health & GEO Check (`WooCommerce -> Bazaar Radar AI`):** computes average store **GEO Score (0–100)**, flags missing brand/GTIN/specs, detects title cannibalization pairs, counts published OOS pages, and gives direct edit links for every flagged product.
