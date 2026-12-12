---
name: bazaar-radar
description: >
  Multilingual agentic commerce intelligence (v0.7.0): deterministic currency normalization
  (IRT/IRR/USD/EUR), Spec-Veto entity resolution, GS1/GTIN validation + Open Beauty/Food/Products
  Facts auto-routing, unit-price & shrinkflation detection, counterfeit physics guard,
  compatibility rules, dual UCP+ACP merchant feed linter with HTTP/2 multi-format destination
  checks (JSON-LD/Microdata/OpenGraph), zero-API SearXNG/ddgs 30-day anti-slop research with
  BM25 pruning, W3C PROV-O Ed25519 receipts + AP2 mandate drafts, and e-commerce SEO/GEO audits.
  Use when normalizing product queries, linting feeds, auditing e-commerce SEO/GEO, checking
  product compatibility or authenticity, detecting fake reviews/slop, or verifying offers.
license: Apache-2.0
---

# Bazaar Radar Agent Skill (`v0.7.0`)

Use `bazaar-radar` whenever a task involves multilingual commerce data (`en`, `fa`), merchant feed QA (`Google UCP` + `OpenAI/Stripe ACP 2026`), e-commerce SEO/GEO readiness, price-scale or shrinkflation verification, product compatibility, anti-slop review analysis, or `UCP-over-MCP` tool invocation.

## Core Invariants

1. **Deterministic Math First (Zero LLM API Keys):** Never ask an LLM to parse `IRR`/`IRT`/`USD`/`EUR`, detect 10x/100x price errors, check GS1 GTIN check digits, compute unit prices, score GEO readiness, update Bayesian seller trust, or sign `Ed25519` receipts/AP2 mandate drafts. Always call the deterministic CLI, Python library, or MCP tools (`< 5 ms` hot paths).
2. **Honest Evidence (`W3C PROV-O`):** Preserve `status`, `source_uri`, `observed_at`, and `expires_at` on every claim. Never fabricate prices, specs, or links.
3. **Fail-Closed Networking:** All outbound HTTP fetches MUST go through `SafeFetcher` + `SSRFGuard` (blocks private/loopback/link-local IPs across every redirect hop and respects `robots.txt`).
4. **MIOU-Safe (`MIOU-Safe-v1`):** Never read browser cookies, local profiles, or execute hidden code. Never auto-charge payments (`PurchaseMandateDraft` is a signed intent draft only).

## Running From Any Workspace (Direct PyPI via `uvx`)

If installed globally (`uv tool install 'bazaar-radar[search]'` or `pip install bazaar-radar`), run `bazaar-radar ...` directly. Otherwise run zero-install via `uvx`:

```bash
# Lint a merchant feed against BOTH Google UCP and OpenAI/Stripe ACP 2026 rules
uvx bazaar-radar lint feed.json --lang fa --spec both
uvx bazaar-radar lint feed.json --lang en --spec both --json --fail-on-error

# Lint with live destination parity (JSON-LD + Microdata + OpenGraph) & OpenFacts GTIN check
uvx bazaar-radar lint feed.json --lang en --spec both --check-destination --check-open-facts

# Deterministic e-commerce SEO & GEO audit (robots.txt, facet URLs, HTML, /llms.txt)
uvx bazaar-radar seo-audit --robots robots.txt --urls urls.txt --html product.html --llms llms.txt --check-llms-links

# Normalize multilingual query & parse currency deterministically
uvx bazaar-radar normalize "شارژر فست شارژ تایپ سی تا ۲.۵ میلیون تومان" --lang fa
uvx bazaar-radar normalize 'Fast charge Type-C powerbank under $49.99' --lang en

# 30-day multi-source anti-slop market research (RSS, URLs, or zero-API SearXNG/ddgs search)
uvx --from 'bazaar-radar[search]' bazaar-radar research "65W GaN USB-C charger" --web-search --lang en

# Verify an Ed25519 SignedDecisionReceipt
uvx bazaar-radar verify receipt.json --public-key "<base64-pubkey>"

# Run offline Sleep-Time Consolidator (48h TTL purge + Quorum >= 5)
uvx bazaar-radar consolidate

# Start FastAPI Web Linter (/linter) + UCP Manifest (/.well-known/ucp) + MCP (/mcp/)
uvx bazaar-radar serve --host 127.0.0.1 --port 8088

# Start stdio MCP server
uvx bazaar-radar mcp --transport stdio
```

## All 9 MIOU-Safe MCP Tools

| Tool | Read-Only | Open-World | Purpose |
| :--- | :---: | :---: | :--- |
| `bazaar_normalize_query` | Yes | No | Unicode/BiDi + `O(n)` Aho-Corasick synonyms + exact `Decimal` currency |
| `bazaar_research_market` | Yes | Yes | 30-day multi-source research + SimHash/MinHash anti-slop + `Alert Lane` |
| `bazaar_lint_feed` | Yes | Yes | Dual `UCP + ACP` linter (`spec="ucp"\|"acp"\|"both"`): 10x/100x, GTIN, specs, freshness |
| `bazaar_verify_offer_evidence` | Yes | Yes | `W3C PROV-O` reconciliation + `Ed25519`-signed `SignedDecisionReceipt` |
| `bazaar_assess_regret` | Yes | No | 30-day buy-now vs. wait-for-drop verdict + 60–90d fake-discount check |
| `bazaar_check_compatibility` | Yes | No | Electronics (`E-Marker`, `PPS`, missing brick) & skincare (`Retinol + AHA/BHA`) checks |
| `bazaar_audit_seo_geo` | Yes | No | `robots.txt` AI governance, facet bloat, cannibalization, OOS equity, GEO score (`0–100`), `/llms.txt` |
| `bazaar_catalog_search` | Yes | No | Open-core search via registered `ICatalogProvider` plugins (e.g. WooCommerce/Shopify) |
| `bazaar_create_checkout_link` | No | No | Idempotent checkout URL + optional `Ed25519` `PurchaseMandateDraft` (`AP2-Mandate-Draft-v1`) |

## Key In-Process Python Modules (Zero Network Overhead)

- **Identity & Compliance:** `bazaar_radar.normalizer.entity_matcher` (`Spec-Veto ER`), `bazaar_radar.normalizer.gs1` (GS1 Modulo-10 GTIN), `bazaar_radar.normalizer.compatibility`
- **Authenticity & Value:** `bazaar_radar.evidence.authenticity` (counterfeit & physics guard), `bazaar_radar.regret.unit_price` (per-100g/100ml + shrinkflation), `bazaar_radar.regret.shadow_guard`
- **SEO & GEO (`v0.6.0+`):** `bazaar_radar.seo` (`audit_robots_txt`, `recommend_robots_policy`, `audit_faceted_urls`, `detect_cannibalization`, `audit_oos_lifecycle`, `score_page_geo_readiness`, `generate_llms_txt`, `validate_llms_txt`, `check_llms_txt_links`)
- **Zero-API Search & Storefront Bridges (`v0.7.0`):** `bazaar_radar.research.providers.MetaSearchSourceProvider`, `bazaar_radar.research.bm25_prune`, `bazaar_radar.connectors` (`WooCommerceMcpCatalogAdapter`, `ShopifyUcpCatalogAdapter`, `OpenFactsClient.lookup_gtin_auto`) and 1-click WooCommerce plugin in `packages/woocommerce-plugin/`
