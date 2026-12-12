<div align="center">

![Bazaar Radar Banner](docs/assets/banner-en.jpg)

# Bazaar Radar

**Fast, deterministic commerce intelligence for AI shopping agents and online stores — zero LLM API keys, under 5 ms.**

[![PyPI](https://img.shields.io/pypi/v/bazaar-radar?color=2563eb&style=flat-square)](https://pypi.org/project/bazaar-radar/)
[![License](https://img.shields.io/badge/license-Apache--2.0-475569?style=flat-square)](LICENSE)
[![Zero API Keys](https://img.shields.io/badge/LLM_API_Keys-Zero_Required-10b981?style=flat-square)](#why-bazaar-radar-exists)
[![Latency](https://img.shields.io/badge/hot_path-%3C_5ms-0891b2?style=flat-square)](#benchmarks)
[![Protocols](https://img.shields.io/badge/protocols-UCP_%2B_ACP_%2B_AP2_%2B_MCP-7c3aed?style=flat-square)](#what-bazaar-radar-actually-does)
[![Google Schema Sync](https://img.shields.io/badge/Google_Schema-Auto_Synced_Weekly-ea580c?style=flat-square)](#weekly-google--schemaorg-spec-sync)
[![Security](https://img.shields.io/badge/security-MIOU--Safe--v1-0d9488?style=flat-square)](SECURITY.md)
[![WooCommerce](https://img.shields.io/badge/WooCommerce-1--Click_Plugin-4f46e5?style=flat-square)](packages/woocommerce-plugin/)
[![Glama MCP](https://glama.ai/mcp/servers/AvidGroup-Rep/bazaar-radar/badges/score.svg)](https://glama.ai/mcp/servers/AvidGroup-Rep/bazaar-radar)
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-avidgroup-rep-bazaar-radar-fe151966/badge.svg)](https://www.tensorblock.co/mcp/servers/github-avidgroup-rep-bazaar-radar-fe151966)

**English** · [Persian](README.fa.md) · [Arabic](docs/i18n/ar/README.md) · [Turkish](docs/i18n/tr/README.md) · [Russian](docs/i18n/ru/README.md) · [Hindi](docs/i18n/hi/README.md) · [Spanish](docs/i18n/es/README.md) · [Portuguese (BR)](docs/i18n/pt-BR/README.md) · [Indonesian](docs/i18n/id/README.md) · [Chinese](docs/i18n/zh-CN/README.md) · [German](docs/i18n/de/README.md) · [French](docs/i18n/fr/README.md)

</div>

---

## Why Bazaar Radar Exists

Point an LLM straight at raw product feeds or live shopping pages and the same ugly failures show up in the first hour:

- **One missing zero ruins a catalog:** A `$30` USB-C charger goes live at `$300`, or a `500 g` jar quietly shrinks to `420 g` at the same shelf price — and the model still calls it a "great deal".
- **Fake reviews and copy-pasted advertorials fool the prompt:** Twenty 5-star reviews posted in the same hour, or the exact same sponsored review copied across fifteen blogs, read like honest buyer consensus.
- **Bad variant merges break price comparison:** A `30 ml` serum gets merged with a `50 ml` bottle, a `2-pack` gets compared against a single unit, or a `20,000 mAh` powerbank claiming `110 g` slips through without a single warning.

**Bazaar Radar fixes all of this deterministically in Python 3.12+.** Every hot path runs in **under 5 ms**, reads **zero browser cookies**, enforces fail-closed SSRF checks on every redirect hop, and keeps its self-improving SQLite memory under **100 MB** by default (or grows without limits via `StorageLimits.unlimited()`).

> [!IMPORTANT]
> **Host-LLM Native — <mark>Zero LLM API Keys Required</mark>**
>
> When Bazaar Radar runs as an MCP server or Agent Skill inside Antigravity, Claude, Codex, or Cursor, **your host model already handles reasoning**. Calling a second LLM inside an MCP tool doubles token bills, adds seconds of lag, and breaks one-command `uvx` installs. Bazaar Radar stays 100% local, deterministic, and instant — while leaving an optional `ILlmRouter` port open if you ever want standalone CLI summarization.

---

## What Bazaar Radar Actually Does

### 1. For Store Owners & Merchants (Zero Storefront Slowdown)

> [!TIP]
> **Make your store readable by BOTH Google Gemini (`UCP`) and ChatGPT Shopping (`ACP`) in 60 seconds:**
> 1. **1-Click WooCommerce Plugin (`~15 KB` zip):** Download `bazaar-radar-woocommerce.zip` from [GitHub Releases](https://github.com/AvidGroup-Rep/bazaar-radar/releases), upload in WordPress Admin, and activate. Your store immediately exposes `/.well-known/ucp`, a 3-tool read-only MCP endpoint, a **5-minute Transient-cached + `ETag/304` OpenAI ACP feed (`/wp-json/bazaar-radar/v1/acp-feed`)**, a **6-hour cached `/llms.txt`**, opt-in `robots.txt` AI crawler governance, Google 2026 `Product` & `ProductGroup` JSON-LD, and a 1-click Admin Health + GEO Score audit. **Zero code runs on customer page loads — repeated AI agent polls hit 0 database queries.**
> 2. **Dual-Protocol Feed Linter (`UCP + ACP`) & SEO/GEO Audit:** Catch 10x/100x price typos, titles over 150 chars, `"N/A"` brand placeholders, bad GTIN check digits, missing category specs, live checkout price/brand drift, and `robots.txt`/facet/OOS SEO issues locally or in CI.

```bash
# Lint with live destination parity (JSON-LD + Microdata + OpenGraph) & OpenFacts barcode check
uvx bazaar-radar lint feed.json --lang en --spec both --check-destination --check-open-facts --fail-on-error

# Run deterministic SEO & GEO audit (robots.txt, facet URLs, HTML, /llms.txt)
uvx bazaar-radar seo-audit --robots robots.txt --urls urls.txt --html product.html --llms llms.txt

# Or open the free local Web Linter UI at http://127.0.0.1:8088/linter
uvx bazaar-radar serve --host 127.0.0.1 --port 8088
```

### 2. For Shopping Agents, Marketplaces & Catalog Teams
- **<mark>Spec-Veto Entity Resolution</mark> (`< 0.2 ms`):** Merges identical SKUs across noisy websites using exact `GTIN`/`MPN` blocking and hard spec vetoes (`30 ml != 50 ml`, cosmetic `shade 01 != 02`, `2-pack != 4-pack`, `128 GB != 256 GB` — while never confusing `5G` cellular tags with `5 g` weight). Only the 2–5% truly ambiguous pairs get flagged for LLM review.
- **<mark>GS1 / GTIN Check-Digit + Open Beauty, Food & Products Facts</mark>:** Mathematically rejects fake/typo barcodes (`GTIN-8/12/13/14`) in `< 0.01 ms`, skips internal store-scale prefixes (`02`/`04`/`20–29`) before hitting the network, parses **GS1 Digital Link** URIs, and auto-routes opt-in lookups across **Open Beauty, Food, and Products Facts** (`lookup_gtin_auto` + `--check-open-facts`).
- **<mark>HTTP/2 SafeFetcher, Multi-Format Extraction (`0.15 ms`) & Zero-LLM Spec Parity</mark>:** Reuses a persistent `HTTP/2` pool with Singleflight variant deduplication (10 color/size variants sharing one URL trigger 1 request), caps streams at `400 KB`, trips a `0.00 ms` protective domain cooldown on `429` or CAPTCHA pages without ever attempting to bypass challenges, and extracts `JSON-LD` + HTML `Microdata` + `OpenGraph` + `additionalProperty` specs to catch live price, stock, and numeric spec drift (`DESTINATION_SPEC_MISMATCH`).
- **<mark>Unit-Price Normalizer & Shrinkflation Guard</mark>:** Parses bilingual quantities (`3 x 50 ml`, `1.2 kg`, `4-pack`) into standardized unit prices (`per 100 g`, `per 100 ml`, `per 1 pc`, `per 1 m`) and flags hidden pack-size drops (`500 g -> 420 g` at the same shelf price).
- **<mark>Counterfeit, Repack & Physical-Sanity Guard</mark>:** Catches title-vs-description contradictions (title claims `"Original"` while description hides `"Grade A / Repack / No Box"`), suspicious brand price floors, and physically impossible specs (like a `20,000 mAh` powerbank claiming `110 g`).
- **<mark>Compatibility & Conflict Rules (`bazaar_check_compatibility`)</mark>:** Sub-0.05 ms declarative YAML rules catching electronics mismatches (`> 60W` USB-C needing a `5A E-Marker` cable, Samsung `45W` needing `PPS`, Lightning vs. USB-C, missing adapter in box) and skincare conflicts (`Retinol + AHA/BHA`, comedogenic oils on oily skin, fragrance on sensitive skin).
- **<mark>Zero-API Search (`SearXNG` / `ddgs`), `BM25` Context Pruner (`0.43 ms`) & 30-Day Anti-Slop</mark>:** Discovers web sources through a local `SearXNG` sidecar (`ops/searxng/`, `trust_env=False`) or opt-in `ddgs` fallback alongside RSS and YouTube transcripts; preserves Markdown spec tables, prunes ~78% of page boilerplate via pure-Python `BM25` while pinning `[Structured Product Data]` at the top, collapses copy-pasted promo posts (`SimHash` + `MinHashLSH`), flags review rings (`NetworkX`), and isolates urgent warnings into **`Alert Lane`**.
- **<mark>Regret Math, Fake-Discount Detection & Post-Purchase `Shadow Guard`</mark>:** Spots 60–90 day pre-sale markups (`detect_fake_discount`), computes true **Total Landed Cost** (item + shipping + installment fee), and watches active orders during your cancellation/return window for sudden price drops (`ShadowGuard`).
- **<mark>Zero-Bias Ranking & Crawl-Cost Guards</mark>:** Organic ranking is CI-tested (`50-case gate`) so sponsored/affiliated flags have strictly `0.0` effect on rank order. Built-in `DomainLayoutDriftGuard`, `compute_adaptive_recrawl_hours` (`AIMD`), and `build_canonical_cache_key` cut crawl waste and repeated LLM/search queries by 60–80%.
- **<mark>E-Commerce SEO & GEO Audit Suite (`bazaar_audit_seo_geo` + `seo-audit` CLI)</mark> (`< 0.5 ms`):**
  - **AI Crawler Governance:** Audits `robots.txt` separating shopping/search bots (`OAI-SearchBot`, `PerplexityBot`, `Googlebot`) from training-only bots (`GPTBot`, `Google-Extended`, `CCBot`).
  - **Faceted URL Bloat & Out-of-Stock Equity Guard:** Catches crawl-trap params (`?sort=`, `?utm_*`), multi-filter index bloat, hard-404 equity loss, and `InStock` schema vs. `out_of_stock` feed drift.
  - **Cannibalization Detector:** Reuses `Spec-Veto ER` + `MinHashLSH` to consolidate competing product URLs without merging distinct variants.
  - **GEO Readiness Scorer (0–100) & Cached `/llms.txt`:** Scores first-100-word spec density, spec tables, `hasMerchantReturnPolicy`/`shippingDetails`, and `product_highlight` bullets; WooCommerce plugin `v0.6.0` serves a 6-hour Transient-cached + `ETag/304` `/llms.txt` automatically.
- **<mark>Cryptographic Receipts & Google AP2-Ready Mandates</mark>:** Every verified offer can emit an `Ed25519`-signed `SignedDecisionReceipt` (`W3C PROV-O` + `RFC 8785 JCS`) and an optional **`PurchaseMandateDraft` (`AP2-Mandate-Draft-v1`)** binding the exact SKU hash, price ceiling, seller, and expiry with fail-closed verification.

---

## Architecture

```mermaid
flowchart LR
  IN["Queries · Feeds · Barcodes · URLs"] --> NORM["1. Normalizer & Identity\nBiDi · Synonyms · Decimal Money · GS1/GTIN · Spec-Veto ER"]
  NORM --> EV["2. Evidence & Safety\nFail-Closed SSRF · Anti-Slop · Review Rings · Authenticity · Compatibility"]
  EV --> REC["3. Verifier, Dual Linter & SEO/GEO\nGoogle UCP + OpenAI ACP · SEO/GEO · PROV-O + Ed25519 · AP2 Mandate"]
  REC --> MEM["4. Compact / Unlimited Brain\nWITHOUT ROWID SQLite · O(1) Bayesian Trust · 2KB LogQuantileSketch"]
  REC --> REG["5. Regret & Value Math\nBuy-Now vs Wait · 60-90d Fake Discount · Unit-Price & Shrinkflation"]
  MEM --> IFACE["6. Interfaces\nPyPI Lib · CLI · /linter UI · /.well-known/ucp · 9 MCP Tools · WooCommerce v0.6"]
  REG --> IFACE
```

### How It Compares

| Capability | Bazaar Radar (`Apache-2.0`) | Cookie-Reading Scrapers | Raw LLM Wrappers |
| :--- | :---: | :---: | :---: |
| **Security (`MIOU-Safe-v1`, zero browser cookies)** | $\color{#16a34a}{\textsf{Yes (CI-enforced)}}$ | $\color{#dc2626}{\textsf{Reads local cookies}}$ | $\color{#64748b}{\textsf{N/A}}$ |
| **Dual Google UCP + OpenAI/Stripe ACP 2026 linter** | $\color{#16a34a}{\textsf{Yes (CLI + MCP + Woo)}}$ | $\color{#dc2626}{\textsf{No}}$ | $\color{#dc2626}{\textsf{No}}$ |
| **10x / 100x currency typos & Shrinkflation math** | $\color{#16a34a}{\textsf{Yes (< 0.1 ms)}}$ | $\color{#dc2626}{\textsf{No}}$ | $\color{#dc2626}{\textsf{Hallucination-prone}}$ |
| **Spec-Veto ER + GS1/GTIN + Counterfeit guard** | $\color{#16a34a}{\textsf{Yes (< 0.2 ms)}}$ | $\color{#dc2626}{\textsf{No}}$ | $\color{#d97706}{\textsf{High token cost}}$ |
| **Anti-slop `SimHash` + `MinHashLSH` + review rings** | $\color{#16a34a}{\textsf{2.75 ms / 20 docs}}$ | $\color{#dc2626}{\textsf{No}}$ | $\color{#d97706}{\textsf{High token cost}}$ |
| **`Ed25519` PROV-O receipts & AP2 Mandate Drafts** | $\color{#16a34a}{\textsf{0.19 ms sign+verify}}$ | $\color{#dc2626}{\textsf{No}}$ | $\color{#dc2626}{\textsf{No}}$ |
| **Zero-bias ranking (immune to sponsored flags)** | $\color{#16a34a}{\textsf{Yes (50-case gate)}}$ | $\color{#dc2626}{\textsf{No}}$ | $\color{#dc2626}{\textsf{Prompt-injectable}}$ |

---

## Quick Install (PyPI, `uvx`, or Agent Skill)

Bazaar Radar is published on **PyPI** (`bazaar-radar`), with all locale packs (`en`, `fa`) bundled inside the wheel.

```bash
# Run immediately with zero setup (uvx)
uvx bazaar-radar normalize "Fast charge Type-C powerbank under $49.99" --lang en

# Or install as a Python library / CLI
pip install bazaar-radar

# Or install as an Agent Skill (Antigravity, Claude Code, Codex, Cursor, Gemini CLI)
npx skills add AvidGroup-Rep/bazaar-radar
```

Manual skill placement (copy `skills/bazaar-radar/`):
- **Antigravity / Codex / Cursor (workspace):** `<project>/.agents/skills/bazaar-radar/`
- **Antigravity / Codex (global):** `~/.agents/skills/bazaar-radar/`
- **Claude Code (global):** `~/.claude/skills/bazaar-radar/`

---

## MCP Server Setup (`MIOU-Safe-v1`)

Bazaar Radar exposes **9 annotated MCP tools** (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`, strict JSON schemas) plus `GET /.well-known/ucp`.

### Google Antigravity (`mcp_config.json`) & Claude Desktop (`claude_desktop_config.json`)
```json
{
  "mcpServers": {
    "bazaar-radar": {
      "command": "uvx",
      "args": ["bazaar-radar", "mcp", "--transport", "stdio"]
    }
  }
}
```

### OpenAI Codex (`~/.codex/config.toml`)
```toml
[mcp_servers.bazaar-radar]
command = "uvx"
args = ["bazaar-radar", "mcp", "--transport", "stdio"]
```

### Cursor (`.cursor/mcp.json`)
```json
{
  "mcpServers": {
    "bazaar-radar-http": {
      "url": "http://127.0.0.1:8088/mcp/"
    }
  }
}
```

### All 9 MCP Tools

| Tool | `readOnlyHint` | `openWorldHint` | What It Does |
| :--- | :---: | :---: | :--- |
| `bazaar_normalize_query` | `true` | `false` | Unicode/BiDi cleanup, `O(n)` synonyms, exact currency extraction |
| `bazaar_research_market` | `true` | `true` | 30-day research (RSS, URLs, zero-API `SearXNG`/`ddgs`), `BM25` pruning, `Alert Lane` |
| `bazaar_lint_feed` | `true` | `true` | Dual Google UCP + OpenAI ACP (`spec=ucp\|acp\|both`), 10x/100x typos, specs, TTL |
| `bazaar_verify_offer_evidence` | `true` | `true` | `W3C PROV-O` claim reconciliation + `Ed25519` signed receipt |
| `bazaar_assess_regret` | `true` | `false` | 30-day buy-now vs. wait verdict |
| `bazaar_check_compatibility` | `true` | `false` | Electronics & skincare compatibility, conflict, and missing-accessory checks |
| `bazaar_audit_seo_geo` | `true` | `false` | AI crawler `robots.txt`, faceted URL bloat, GEO score (0–100), and `/llms.txt` audit |
| `bazaar_catalog_search` | `true` | `false` | Search through registered `ICatalogProvider` plugins |
| `bazaar_create_checkout_link` | `false` | `false` | Idempotent checkout URL + optional `AP2` `PurchaseMandateDraft` (never auto-charges) |

---

## Real Output Examples

```bash
uvx bazaar-radar normalize "Fast charge Type-C powerbank under $49.99" --lang en
```
```json
{
  "original_query": "Fast charge Type-C powerbank under $49.99",
  "locale": "en",
  "normalized_text": "fast charge type-c powerbank under $49.99",
  "expanded_text": "fast_charging usb_c power_bank under $49.99",
  "canonical_terms": ["fast_charging", "usb_c", "power_bank"],
  "extracted_money": {
    "amount_minor": 4999,
    "currency": "USD",
    "original_text": "Fast charge Type-C powerbank under $49.99",
    "was_converted_from_rial": false,
    "confidence": 0.98
  }
}
```

```bash
uvx bazaar-radar lint tests/fixtures/sample_feed_en.json --lang en --spec both
```
```text
                    Bazaar Radar Merchant Feed Lint Report
┌──────────┬──────────┬───────────────────────────┬───────────────────────────┐
│ Item ID  │ Severity │ Code                      │ Message                   │
├──────────┼──────────┼───────────────────────────┼───────────────────────────┤
│ en-chg-2 │ error    │ CURRENCY_SCALE_MISMATCH_… │ Price is ~10x off         │
│          │          │                           │ category median (likely   │
│          │          │                           │ currency scale mismatch). │
│ en-chg-2 │ error    │ MISSING_REQUIRED_SPEC     │ Missing required category │
│          │          │                           │ specification: wattage_w. │
│ en-chg-2 │ warning  │ VAGUE_CLAIM_WITHOUT_SPEC  │ Vague marketing claim     │
│          │          │                           │ 'fast charge' requires    │
│          │          │                           │ explicit spec             │
│          │          │                           │ 'wattage_w'.              │
└──────────┴──────────┴───────────────────────────┴───────────────────────────┘
Feed lint found issues requiring merchant attention. (items=5, errors=2, warnings=1)
```

---

## Benchmarks

Measured offline on Python 3.12+ (`uv run pytest tests/benchmarks/test_storage_ceiling.py` and `scripts/preflight.py --bench-only`):

| Path / Budget Gate | Measured (p95) | Hard Limit | Result |
| :--- | :---: | :---: | :---: |
| Query normalization + currency parse | $\color{#0284c7}{\textsf{0.28 ms}}$ | `< 2.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Anti-slop `SimHash` + `MinHashLSH` (20 docs) | $\color{#0284c7}{\textsf{2.75 ms}}$ | `< 5.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Spec-Veto ER + GS1 check-digit + Compatibility | $\color{#0284c7}{\textsf{< 0.20 ms}}$ | `< 1.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Unit-price / Shrinkflation + Counterfeit guard | $\color{#0284c7}{\textsf{< 0.20 ms}}$ | `< 0.5 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Multi-format page extract (`JSON-LD + Microdata + OG`) | $\color{#0284c7}{\textsf{0.15 ms}}$ | `< 2.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Pure-Python `BM25` context pruner (~78% noise cut) | $\color{#0284c7}{\textsf{0.43 ms}}$ | `< 2.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| `Ed25519` receipt / AP2 mandate sign + verify | $\color{#0284c7}{\textsf{0.19 ms}}$ | `< 1.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| 60x concurrent API/MCP burst (`preflight.py`) | $\color{#0284c7}{\textsf{p50 3.33 ms · 0.47 MiB}}$ | `0 errors` | $\color{#16a34a}{\textsf{PASS}}$ |
| Compact brain storage (10M simulated annual events) | $\color{#7c3aed}{\textsf{< 50 MB}}$ | `< 100 MB` | $\color{#16a34a}{\textsf{PASS}}$ |

> [!NOTE]
> **Single-Server In-Process Mode:** Already running FastAPI, Django, or Taskiq workers? Import `bazaar_radar` directly as a Python library (`0 ms` network hop, `< 10 MB` default RAM per worker). Only run `bazaar-radar serve` when you want the `/linter` web UI or an external MCP endpoint.

---

## Customizing & Evolving Datasets

Every store owner or catalog team can tune accuracy without editing Python code by updating the schema-validated files under `locales/<lang>/` — or registering private runtime overlays via `register_locale_overlay()`:

| Dataset (`locales/<lang>/`) | What You Can Tune | Direct Effect |
| :--- | :--- | :--- |
| `category_specs.yaml` | Categories, required specs, vague terms, price bands | Catches missing specs and 10x/100x price mistakes in your niche |
| `category_taxonomy.json` *(optional)* | Map thousands of leaf slugs to base archetypes in `O(1)` | Full catalog coverage without duplicating rules |
| `compatibility_rules.yaml` | Electronics & skincare compatibility/conflict rules | Domain-expert warnings in `< 0.05 ms` |
| `synonyms.json` | Customer slang, abbreviations, colloquial queries | Better search recall and higher Redis cache hit rates |
| `brand_aliases.json` *(optional)* | Multilingual brand spellings and typos | Cleaner cross-site SKU merging |
| `slop_patterns.yaml` | Advertorial templates, fluff phrases, counterfeit cues | Sharper fake-review filtering |

> [!TIP]
> Step-by-step examples for manual edits, private `register_locale_overlay()` hooks, and automatic `Quorum >= 5` self-evolution: [Customizing & Evolving Datasets](docs/i18n/en/knowledge-datasets-guide.md).

---

## Weekly Google & Schema.org Spec Sync

> [!IMPORTANT]
> **Automated Weekly Drift Monitor — Always Current With Upstream Commerce Specs**
>
> Structured data requirements (`ProductGroup`, `CategoryCode`, strict `Offer.priceValidUntil` expiry, `MerchantReturnPolicy`) change quietly. A weekly GitHub Actions workflow ([`google-schema-sync.yml`](.github/workflows/google-schema-sync.yml)) powered by [`scripts/sync_google_schemas.py`](scripts/sync_google_schemas.py) checks the official **Google Product Taxonomy** and **Schema.org** releases against [`docs/schemas/google_schema_baseline.json`](docs/schemas/google_schema_baseline.json) and opens a reviewable issue whenever upstream properties drift — keeping both the Feed Linter and WooCommerce plugin aligned without surprise breaking commits.

---

## Extending Without Forking

1. **Add a language pack in under 30 minutes:** Drop 5 schema-validated files under `locales/<lang>/` and run `uv run pytest tests/unit/test_locale_packs.py`. Guide: [ADD_NEW_LOCALE.md](docs/i18n/ADD_NEW_LOCALE.md).
2. **Official connectors & WordPress plugin (`bazaar_radar.connectors`):**
   - **WordPress / WooCommerce plugin (`packages/woocommerce-plugin/`):** Zero-Composer, HPOS-ready, PHP 7.4–8.4 plugin with `/.well-known/ucp`, 3-tool read-only MCP, 5-min Transient-cached + `ETag/304` OpenAI ACP feed (`/acp-feed`), 6-hour cached `/llms.txt`, opt-in `robots.txt` AI crawler governance, Google 2026 `Product`/`ProductGroup` JSON-LD, 1-click Admin Health + GEO Score + Cannibalization audit, and optional `HMAC-SHA256` price/stock webhooks.
   - **`WooCommerceMcpCatalogAdapter`, `ShopifyUcpCatalogAdapter`, & `OpenFactsClient`:** Query stores over MCP/UCP or enrich barcodes across Open Beauty, Food, and Products Facts instead of scraping brittle HTML.
   - **`ExternalMcpBridge` (disabled by default):** Bridge vetted external MCP servers behind explicit allowlists, `SSRFGuard`, `readOnlyHint=true`, and anti-poisoning sanitization.
3. **Private plugins (Open-Core):** Register proprietary marketplace adapters in a separate package under `[project.entry-points."bazaar_radar.plugins"]` — loaded automatically by `discover_plugins()` with zero core edits.

---

## Development & Verification

```bash
git clone https://github.com/AvidGroup-Rep/bazaar-radar.git
cd bazaar-radar
uv sync --dev

uv run ruff check .
uv run mypy --strict src tests
uv run bandit -r src -q
uv run pytest -v
```

### Docs & Schemas
- **E-Commerce SEO & GEO Guide (`v0.6.0`):** [English](docs/i18n/en/seo-geo-guide.md) · [Persian](docs/i18n/fa/seo-geo-guide.md)
- **Customizing & Evolving Datasets:** [English](docs/i18n/en/knowledge-datasets-guide.md) · [Persian](docs/i18n/fa/knowledge-datasets-guide.md)
- **Architecture:** [English](docs/i18n/en/architecture.md) · [Persian](docs/i18n/fa/architecture.md)
- **MCP & UCP Guide:** [English](docs/i18n/en/mcp-guide.md) · [Persian](docs/i18n/fa/mcp-guide.md)
- **Merchant Feed Linter:** [English](docs/i18n/en/linter-guide.md) · [Persian](docs/i18n/fa/linter-guide.md)
- **Bounded Learning Brain:** [English](docs/i18n/en/learning-brain.md) · [Persian](docs/i18n/fa/learning-brain.md)
- **JSON Schemas:** [`docs/schemas/`](docs/schemas/) · [SECURITY.md](SECURITY.md) · [CONTRIBUTING.md](CONTRIBUTING.md) · [LICENSE](LICENSE)
