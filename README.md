<div align="center">

![Bazaar Radar Banner](docs/assets/banner-en.jpg)

# Bazaar Radar

**Deterministic commerce intelligence, anti-slop review filtering, merchant feed linter, scalable compact learning memory, and `UCP-over-MCP` server.**

[![Version](https://img.shields.io/badge/release-v0.5.0-2563eb?style=flat-square)](https://github.com/AvidGroup-Rep/bazaar-radar/releases)
[![License](https://img.shields.io/badge/license-Apache--2.0-475569?style=flat-square)](LICENSE)
[![Zero API Keys](https://img.shields.io/badge/LLM_API_Keys-Zero_Required-10b981?style=flat-square)](#why-bazaar-radar-exists)
[![Latency](https://img.shields.io/badge/hot_path-%3C_5ms-0891b2?style=flat-square)](#benchmarks)
[![Memory](https://img.shields.io/badge/storage-Compact_%7C_Unlimited-7c3aed?style=flat-square)](#benchmarks)
[![Google Schema Sync](https://img.shields.io/badge/Google_Schema-Auto_Synced_Weekly-ea580c?style=flat-square)](#automated-google--schemaorg-commerce-spec-sync)
[![Security](https://img.shields.io/badge/security-MIOU--Safe--v1-0d9488?style=flat-square)](SECURITY.md)
[![WooCommerce](https://img.shields.io/badge/WooCommerce-1--Click_Plugin-4f46e5?style=flat-square)](packages/woocommerce-plugin/)
[![Glama MCP](https://glama.ai/mcp/servers/AvidGroup-Rep/bazaar-radar/badges/score.svg)](https://glama.ai/mcp/servers/AvidGroup-Rep/bazaar-radar)

**English** · [Persian](README.fa.md) · [Arabic](docs/i18n/ar/README.md) · [Turkish](docs/i18n/tr/README.md) · [Russian](docs/i18n/ru/README.md) · [Hindi](docs/i18n/hi/README.md) · [Spanish](docs/i18n/es/README.md) · [Portuguese (BR)](docs/i18n/pt-BR/README.md) · [Indonesian](docs/i18n/id/README.md) · [Chinese](docs/i18n/zh-CN/README.md) · [German](docs/i18n/de/README.md) · [French](docs/i18n/fr/README.md)

</div>

---

## Why Bazaar Radar Exists

Hook a general-purpose LLM up to live shopping queries or raw merchant catalogs and three bugs show up on day one:

1. **Broken prices and colloquial specs:** Real shoppers write *"fast charge Type-C powerbank under $49"* or *"65W GaN brick around 40 bucks"*. Raw prompts routinely misparse currency units, confuse watts with battery capacity, or miss regional 10x scale errors.
2. **Advertorials and fake reviews:** The same paid review pasted across fifteen blogs, or twenty 5-star reviews posted in the same hour, looks like genuine consensus to an LLM.
3. **Broken merchant feeds:** Prices drift from the live checkout page, required specs are missing, and a single misplaced zero can list a $30 charger at $300.

Bazaar Radar handles all of this **deterministically** in Python 3.12+. Every hot path runs in under 5 ms, reads zero browser cookies, enforces fail-closed SSRF checks on every redirect hop, and packs its self-improving memory (`WITHOUT ROWID` SQLite, 2-byte `CompactSlotFilter`, and ~2 KB streaming `LogQuantileSketch` price distributions) under **100 MB** by default—or lets it grow without limits via `StorageLimits.unlimited()`.

> [!IMPORTANT]
> **Host-LLM Native — <mark>Zero LLM API Keys Required</mark>**
>
> When Bazaar Radar runs as an MCP server or Agent Skill inside Antigravity, Claude, Codex, or Cursor, **your host model already does the reasoning**. Calling another LLM inside an MCP tool doubles token spend, adds seconds of latency, and breaks zero-config `uvx` installs. Bazaar Radar stays 100% deterministic, local, and instant—while keeping an optional `ILlmRouter` port open if you ever want standalone CLI summarization.

---

## Who Uses It (and How)

### Store Owners & Merchants

> [!TIP]
> **Two zero-code ways to make your store readable by AI shopping agents:**
> 1. **1-Click WooCommerce Plugin (`8 KB` zip):** Download `bazaar-radar-woocommerce.zip` from [GitHub Releases](https://github.com/AvidGroup-Rep/bazaar-radar/releases), upload in WordPress Admin, and activate. Your store immediately exposes `/.well-known/ucp`, a read-only MCP endpoint, `ETag/304` catalog caching, `ProductGroup` JSON-LD, and an in-admin feed health linter.
> 2. **Free Local Web Linter:** Paste or upload any JSON feed to catch 10x currency typos, missing specs, and live price drift in seconds.

```bash
uvx --from git+https://github.com/AvidGroup-Rep/bazaar-radar.git bazaar-radar serve --host 127.0.0.1 --port 8088
# Open http://127.0.0.1:8088/linter in your browser
```

### Shoppers & Shopping Assistants
- **Labeled facts, never guesses:** Every claim is tagged as **verified by manufacturer**, **claimed by seller**, **conflicting**, or **unknown** (`W3C PROV-O`).
- **Advertorial & review-ring filtering:** Near-duplicate promo posts are collapsed (`SimHash` + `MinHashLSH`), and coordinated review bursts are flagged with graph clustering (`NetworkX`).
- **Buy-now vs. wait & fake-discount detection:** Checks 30-day price position, detects 60–90 day pre-sale markups (`detect_fake_discount`), computes true Total Landed Cost (item + shipping + installment fee), and watches for post-purchase price drops inside your cancellation window.
- **Signed decision receipts & AP2 mandates:** Optional `Ed25519` receipts (`SignedDecisionReceipt`) and AP2-ready `PurchaseMandateDraft` envelopes record the exact price ceiling, SKU hash, seller, and expiry behind a recommendation.
- **v0.5.0 Data-Moat & Protocol Suite (`< 0.5 ms` hot paths, zero new heavy deps):**
  - **Dual Google UCP + OpenAI/Stripe ACP 2026 Linter (`--spec both`)** plus a Transient-cached, `ETag/304` `/acp-feed` endpoint in the 1-click WooCommerce `v0.5.0` plugin (zero storefront slowdown).
  - **Spec-Veto Entity Resolution:** GTIN/MPN exact blocking + hard variant veto (`30ml != 50ml`, `shade 01 != 02`, `2-pack != 4-pack`) + borderline LLM routing.
  - **GS1 Digital Link / GTIN Check-Digit Validator** + opt-in async **Open Beauty & Open Food Facts** bridge (`to_evidence_claims`).
  - **Unit-Price & Shrinkflation Guard:** Bilingual net-quantity extraction (`100g`/`100ml`/`1pc`/`1m`) catching hidden pack-size traps.
  - **Counterfeit & Physical-Sanity Guard:** Detects title-vs-description copy/repack contradictions, brand price-floor anomalies, and physically impossible specs (e.g., `20000mAh` at `110g`).
  - **Declarative Compatibility & Conflict Rules (`bazaar_check_compatibility`):** Sub-0.05 ms electronics (`PD/PPS/E-Marker`, missing adapter) and skincare (`Retinol + AHA/BHA`, comedogenic/fragrance) checks.

### Product, SEO & Catalog Teams
- **CI/CD feed gate:** Fail builds automatically when a merchant feed has 10x price errors or missing category specs.
- **30-day market research without SEO noise:** Pulls public RSS, web pages, and YouTube transcripts, collapses duplicate promo copy, and separates urgent low-engagement signals (tariffs, recalls, gateway outages) into an `Alert Lane`.

```bash
# Block broken feeds in CI (exits with code 2 on errors)
uvx --from git+https://github.com/AvidGroup-Rep/bazaar-radar.git bazaar-radar lint feed.json --lang en --fail-on-error

# 30-day anti-slop research across public RSS feeds
uvx --from git+https://github.com/AvidGroup-Rep/bazaar-radar.git bazaar-radar research "65W GaN USB-C charger" --rss https://example.com/feed.xml --lang en
```

---

## Architecture

```mermaid
flowchart LR
  IN["Query / Merchant Feed / URLs"] --> NORM["1. Normalizer\nUnicode & BiDi · O(n) Aho-Corasick · Decimal Currency"]
  NORM --> EV["2. Evidence & Research\nFail-Closed SSRF · robots.txt · SimHash/MinHashLSH · Review Rings"]
  EV --> REC["3. Verifier & Linter\nW3C PROV-O · Ed25519 Receipts · 10x Outlier · Live JSON-LD"]
  REC --> MEM["4. Bounded Brain (<= 100 MB)\n48h TTL · O(1) Bayesian Trust · Partitioned Slop Filter · Quorum>=5"]
  REC --> REG["5. Regret & Landed Cost\nBuy-Now vs Wait · 60-90d Fake Discount · Total Landed Cost"]
  MEM --> IFACE["6. Interfaces\nCLI · /linter UI · /.well-known/ucp · 7 MIOU-Safe MCP Tools"]
  REG --> IFACE
```

### How It Compares

| Capability | Bazaar Radar (`Apache-2.0`) | Cookie-Reading Scrapers | Raw LLM Wrappers |
| :--- | :---: | :---: | :---: |
| **Security (`MIOU-Safe-v1`, zero browser cookies)** | $\color{#16a34a}{\textsf{Yes (CI-enforced)}}$ | $\color{#dc2626}{\textsf{Reads local cookies}}$ | $\color{#64748b}{\textsf{N/A}}$ |
| **Fail-closed SSRF guard across every redirect** | $\color{#16a34a}{\textsf{Yes}}$ | $\color{#d97706}{\textsf{Rarely}}$ | $\color{#dc2626}{\textsf{No}}$ |
| **Exact `IRT`/`IRR`/`USD`/`EUR` math (`Decimal`)** | $\color{#16a34a}{\textsf{Yes (Hypothesis-tested)}}$ | $\color{#d97706}{\textsf{Brittle regex}}$ | $\color{#dc2626}{\textsf{Hallucination-prone}}$ |
| **10x / 100x currency-scale outlier detection** | $\color{#16a34a}{\textsf{Yes (Rial/Toman & USD/cents)}}$ | $\color{#dc2626}{\textsf{No}}$ | $\color{#dc2626}{\textsf{Unreliable}}$ |
| **Anti-slop `SimHash` + `MinHashLSH` + review rings** | $\color{#16a34a}{\textsf{2.75 ms / 20 docs}}$ | $\color{#dc2626}{\textsf{No}}$ | $\color{#d97706}{\textsf{High token cost}}$ |
| **Signed `W3C PROV-O` `Ed25519` receipts** | $\color{#16a34a}{\textsf{0.19 ms sign+verify}}$ | $\color{#dc2626}{\textsf{No}}$ | $\color{#dc2626}{\textsf{No}}$ |
| **Self-improving memory capped under `100 MB`** | $\color{#16a34a}{\textsf{Yes (48h TTL + Quorum)}}$ | $\color{#dc2626}{\textsf{Unbounded}}$ | $\color{#64748b}{\textsf{Stateless}}$ |
| **Zero-bias ranking (immune to sponsored flags)** | $\color{#16a34a}{\textsf{Yes (50-case gate)}}$ | $\color{#dc2626}{\textsf{No}}$ | $\color{#dc2626}{\textsf{Prompt-injectable}}$ |

---

## Install as an Agent Skill or CLI

Locale packs (`en`, `fa`) ship inside the Python wheel, so everything runs from any workspace without cloning the repo.

```bash
# Option A: Install as an Agent Skill (Antigravity, Claude Code, Codex, Cursor, Gemini CLI)
npx skills add AvidGroup-Rep/bazaar-radar

# Option B: Install the global CLI & MCP binary via uv
uv tool install git+https://github.com/AvidGroup-Rep/bazaar-radar.git
bazaar-radar normalize "Fast charge Type-C powerbank under $49.99" --lang en
```

Manual skill placement (copy `skills/bazaar-radar/`):
- **Antigravity / Codex / Cursor (workspace):** `<project>/.agents/skills/bazaar-radar/`
- **Antigravity / Codex (global):** `~/.agents/skills/bazaar-radar/`
- **Claude Code (global):** `~/.claude/skills/bazaar-radar/`

---

## MCP Server Setup (`MIOU-Safe-v1`)

Bazaar Radar exposes **7 annotated MCP tools** (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`, strict JSON schemas) plus `GET /.well-known/ucp`.

### Google Antigravity (`mcp_config.json`) & Claude Desktop (`claude_desktop_config.json`)
```json
{
  "mcpServers": {
    "bazaar-radar": {
      "command": "uvx",
      "args": [
        "--from",
        "git+https://github.com/AvidGroup-Rep/bazaar-radar.git",
        "bazaar-radar",
        "mcp",
        "--transport",
        "stdio"
      ]
    }
  }
}
```

### OpenAI Codex (`~/.codex/config.toml`)
```toml
[mcp_servers.bazaar-radar]
command = "uvx"
args = ["--from", "git+https://github.com/AvidGroup-Rep/bazaar-radar.git", "bazaar-radar", "mcp", "--transport", "stdio"]
```

### Cursor (`.cursor/mcp.json`)
```json
{
  "mcpServers": {
    "bazaar-radar-http": {
      "url": "http://127.0.0.1:8088/mcp/"
    },
    "bazaar-radar-ts-bridge": {
      "command": "node",
      "args": ["/path/to/bazaar-radar/packages/mcp-ts-bridge/dist/index.js"],
      "env": {
        "BAZAAR_RADAR_MCP_URL": "http://127.0.0.1:8088/mcp/"
      }
    }
  }
}
```

### Available MCP Tools

| Tool | `readOnlyHint` | `openWorldHint` | What It Does |
| :--- | :---: | :---: | :--- |
| `bazaar_normalize_query` | `true` | `false` | Unicode/BiDi cleanup, `O(n)` synonyms, exact currency extraction |
| `bazaar_research_market` | `true` | `true` | 30-day multi-source research, anti-slop dedup, `Alert Lane` |
| `bazaar_lint_feed` | `true` | `true` | 10x price outliers, missing specs, vague claims, freshness TTL |
| `bazaar_verify_offer_evidence` | `true` | `true` | `W3C PROV-O` reconciliation + `Ed25519` signed receipt |
| `bazaar_assess_regret` | `true` | `false` | 30-day buy-now vs. wait verdict |
| `bazaar_catalog_search` | `true` | `false` | Search through registered `ICatalogProvider` plugins |
| `bazaar_create_checkout_link` | `false` | `false` | Idempotent checkout URL via `ICatalogProvider` (never auto-charges) |

---

## Real Output Examples

```bash
uv run bazaar-radar normalize "Fast charge Type-C powerbank under $49.99" --lang en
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
uv run bazaar-radar lint tests/fixtures/sample_feed_en.json --lang en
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

Measured offline on Python 3.12 (`uv run pytest tests/benchmarks/test_storage_ceiling.py`):

| Path / Budget Gate | Measured (p95) | Hard Limit | Result |
| :--- | :---: | :---: | :---: |
| Query normalization + currency parse | $\color{#0284c7}{\textsf{0.28 ms}}$ | `< 2.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Anti-slop `SimHash` + `MinHashLSH` (20 docs) | $\color{#0284c7}{\textsf{2.75 ms}}$ | `< 5.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Bayesian seller trust update (`O(1)`) | $\color{#0284c7}{\textsf{0.003 ms}}$ | `< 1.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| `Ed25519` receipt sign + verify | $\color{#0284c7}{\textsf{0.19 ms}}$ | `< 1.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Deterministic lint of 100-item feed | $\color{#0284c7}{\textsf{1.05 ms}}$ | `< 120.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Cross-site product signature (`extract_entity_signature`) | $\color{#0284c7}{\textsf{0.018 ms}}$ | `< 0.5 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Streaming single-offer gate (`lint_single_offer`) | $\color{#0284c7}{\textsf{0.0027 ms}}$ | `< 0.05 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Partitioned 20-review pre-filter (`prefilter_for_distillation`) | $\color{#0284c7}{\textsf{0.55 ms}}$ | `< 2.0 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Experience-density + 60–90d fake discount + Total Landed Cost | $\color{#0284c7}{\textsf{< 0.05 ms}}$ | `< 0.5 ms` | $\color{#16a34a}{\textsf{PASS}}$ |
| Compact brain storage (10M simulated annual events) | $\color{#7c3aed}{\textsf{< 50 MB}}$ | `< 100 MB` | $\color{#16a34a}{\textsf{PASS}}$ |

> [!NOTE]
> **Single-Server In-Process Mode (Zero Extra Services):** If you already run FastAPI or Taskiq workers, import `bazaar_radar` directly as a Python library (`0 ms` network hop, `< 10 MB` default RAM per worker in `CategoryPartitionedSlopFilter`). Only run `bazaar-radar serve` when you want the `/linter` UI or external MCP. Built-in cost guards (`score_review_experience_density`, `build_canonical_cache_key`, `DomainLayoutDriftGuard`, `compute_adaptive_recrawl_hours`) cut crawl waste and downstream LLM tokens before a single prompt is sent.

---

## Customizing & Evolving Datasets (Improve Accuracy Without Touching Code)

Every store owner, catalog team, or developer can directly improve Bazaar Radar's output by editing or extending the plain-text, schema-validated datasets under `locales/<lang>/`—or injecting private overlays at runtime via `register_locale_overlay()`:

| Dataset (`locales/<lang>/`) | What You Can Add / Tune | Direct Impact on Output |
| :--- | :--- | :--- |
| `category_specs.yaml` | New product categories, required specs, vague claims, price bands | Catches missing specs and 10x price errors tailored to your niche |
| `category_taxonomy.json` *(optional)* | Map hundreds/thousands of leaf slugs to base archetypes in `O(1)` | Full catalog coverage without duplicating rules |
| `synonyms.json` | Customer slang, abbreviations, and colloquial search phrases | Better query understanding and higher cache hit rates |
| `brand_aliases.json` *(optional)* | Multilingual brand spellings and common typos | Cleaner cross-site product merging (`CanonicalEntityMatcher`) |
| `slop_patterns.yaml` | Niche advertorial clichés, delivery-only fluff, counterfeit keywords | Sharper fake-review filtering and real buyer caveats |
| `currency_rules.yaml` | Regional price shorthand and multiplier words | Exact `Decimal` price extraction with zero hallucinations |

> [!TIP]
> **Full step-by-step guide with copy-paste examples (manual edits, private `register_locale_overlay()` hooks, and automatic `Quorum >= 5` + `LogQuantileSketch` self-evolution):** see [Customizing & Evolving Datasets](docs/i18n/en/knowledge-datasets-guide.md).

---

## Automated Google & Schema.org Commerce Spec Sync

> [!IMPORTANT]
> **Always Aligned With Latest Google Merchant & Structured Data Specs — <mark>Automated Weekly Drift Monitor</mark>**
>
> E-commerce structured data rules evolve constantly (`Product.category` / `CategoryCode`, strict `Offer.priceValidUntil` expiry enforcement, `ProductGroup` variants, `MerchantReturnPolicy`, `OfferShippingDetails`). Bazaar Radar ships with a weekly GitHub Actions workflow ([`.github/workflows/google-schema-sync.yml`](.github/workflows/google-schema-sync.yml)) powered by [`scripts/sync_google_schemas.py`](scripts/sync_google_schemas.py) that checks the official **Google Product Taxonomy** and **Schema.org** commerce definitions against [`docs/schemas/google_schema_baseline.json`](docs/schemas/google_schema_baseline.json) and opens a **Human-in-the-Loop Issue** with an exact property diff whenever upstream specs change—keeping the Feed Linter (`EXPIRED_PRICE_VALID_UNTIL`, `ProductGroup`, `CategoryCode`) and the 1-click WooCommerce JSON-LD plugin permanently up to date without blind breaking commits.

---

## Extending Without Forking

1. **Add a language pack in < 30 minutes:** Drop 5 schema-validated files under `locales/<lang>/` (`messages.yaml`, `synonyms.json`, `currency_rules.yaml`, `slop_patterns.yaml`, `category_specs.yaml`) and run `uv run pytest tests/unit/test_locale_packs.py`. Guide: [ADD_NEW_LOCALE.md](docs/i18n/ADD_NEW_LOCALE.md).
2. **Official connectors & WordPress plugin (`bazaar_radar.connectors`):**
   - **WordPress / WooCommerce plugin (`packages/woocommerce-plugin/`):** Zero-Composer, HPOS-ready, PHP 7.4–8.4 plugin with `/.well-known/ucp`, read-only MCP, `ETag/304`, built-in 10x price check, `ProductGroup` JSON-LD, and optional `HMAC-SHA256` price/stock webhooks.
   - **`WooCommerceMcpCatalogAdapter` & `ShopifyUcpCatalogAdapter`:** Connect independent stores directly over MCP/UCP instead of fragile HTML scrapers.
   - **`ExternalMcpBridge` (disabled by default):** Bridge vetted external MCP servers (Exa, Tavily, Firecrawl, Meilisearch) behind 4 fail-closed gates—explicit allowlist, `SSRFGuard` on every redirect, `readOnlyHint=true`, and anti-poisoning text sanitization—without inflating your LLM's tool list.
3. **Private plugins (Open-Core pattern):** Keep proprietary marketplace adapters in a separate package and register them under `[project.entry-points."bazaar_radar.plugins"]`. `bazaar_radar.plugins.discover_plugins()` loads them automatically with zero edits to core.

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
- **Customizing & Evolving Datasets:** [English](docs/i18n/en/knowledge-datasets-guide.md) · [Persian](docs/i18n/fa/knowledge-datasets-guide.md)
- **Architecture:** [English](docs/i18n/en/architecture.md) · [Persian](docs/i18n/fa/architecture.md)
- **MCP & UCP Guide:** [English](docs/i18n/en/mcp-guide.md) · [Persian](docs/i18n/fa/mcp-guide.md)
- **Merchant Feed Linter:** [English](docs/i18n/en/linter-guide.md) · [Persian](docs/i18n/fa/linter-guide.md)
- **Bounded Learning Brain:** [English](docs/i18n/en/learning-brain.md) · [Persian](docs/i18n/fa/learning-brain.md)
- **JSON Schemas:** [`docs/schemas/`](docs/schemas/) · [SECURITY.md](SECURITY.md) · [CONTRIBUTING.md](CONTRIBUTING.md) · [LICENSE](LICENSE)
