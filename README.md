# Bazaar Radar

**Open-Core Multilingual Commerce Intelligence, Anti-Slop Verification, Merchant Feed Linter, Bounded Self-Improving Memory (`<= 100 MB`), and `UCP-over-MCP` (`MIOU-Safe-v1`) Toolkit.**

> **Languages:** **English** | [فارسی (Persian RTL)](README.fa.md) | [العربية (Starter)](docs/i18n/ar/README.md) | [Türkçe (Starter)](docs/i18n/tr/README.md)  
> **License:** [Apache-2.0](LICENSE) · **Security Profile:** [`MIOU-Safe-v1`](SECURITY.md) · **Agent Skill:** `npx skills add AvidGroup-Rep/bazaar-radar`

---

## What Problem Does Bazaar Radar Solve?

AI shopping assistants are replacing traditional search bars—yet most commerce AI tools fail on three everyday realities:
1. **Colloquial language & currency traps:** People ask naturally (*"fast charge USB-C adapter under $40"* or *"شارژر فست شارژ زیر ۱.۵ تومن"*), while raw LLMs routinely mix up currencies, 10x Rial/Toman scales, and model specs.
2. **SEO slop & fake reviews:** Paid advertorials duplicated across dozens of blogs and coordinated 5-star review bursts trick ordinary chatbots into recommending poor products.
3. **Unverified claims & broken merchant feeds:** Offers look great in chat until the buyer clicks through and finds an out-of-stock item, a drifted price, or missing technical specs.

**Bazaar Radar** is a deterministic-first, multilingual, open-source toolkit that solves all three—with **zero LLM API keys required**, **zero browser-cookie reading**, **fail-closed SSRF safety**, **sub-5ms hot paths**, and a **self-improving memory engine strictly capped under 100 MB**.

> **Why Zero Internal LLM Calls Matters (Host-LLM Native):** When used as an MCP Server or Agent Skill in Antigravity, Claude, Codex, or Cursor, **your host model is already the reasoning brain**. Calling a second LLM inside MCP tools would double token bills, add seconds of latency, and break zero-config `uvx` installs. Bazaar Radar stays 100% deterministic, instant, and free of API keys—while still offering an optional `ILlmRouter` port if you ever want standalone CLI summarization.

---

## Choose Your Path (Tailored by Role)

### 1. For Everyday Shoppers & Buyers
*You don't need to touch code or GitHub to benefit from Bazaar Radar.*

Any shopping assistant or mini-app powered by Bazaar Radar acts like an **honest, independent buyer's advocate**:
- **Separates fact from hype:** Every product claim is clearly labeled as **verified by manufacturer**, **claimed by seller**, **conflicting**, or **unknown**—never guessed.
- **No more advertorial traps:** Duplicate sponsored posts and suspicious 5-star review rings are automatically down-weighted before recommendations reach you.
- **"Buy now or wait?" shield:** Deterministic 30-day price-position analysis tells you whether today's price is near its 30-day low or likely to drop—and post-purchase shadow checks alert you if the price drops significantly inside your cancellation window.
- **Tamper-evident decision receipts:** Every recommendation can be backed by a cryptographically signed (`Ed25519`) receipt recording exact price, variant, seller, and check timestamp.

---

### 2. For Merchants, Store Owners & E-Commerce Operators
*Zero coding required—use the built-in free Web Linter to make your store visible to AI shopping agents.*

When AI assistants cannot verify your product's wattage, warranty, stock, or exact price, **they silently skip your store**. Bazaar Radar gives you an instant, free **30-second store health check**:
- **Catches catastrophic 10x currency typos** (e.g., mixing Rial and Toman or missing a decimal) using category median outlier detection.
- **Flags missing required category specs** (e.g., writing *"Fast Charge"* without specifying `25W` / `65W` or `USB-C`).
- **Detects stale prices & destination drift:** Optionally checks your live product pages (`JSON-LD schema.org/Offer`) to warn you whenever your feed price or stock differs from your live checkout page.

```bash
# Start the free BiDi (RTL/LTR) Merchant Feed Linter Web UI locally:
uvx --from git+https://github.com/AvidGroup-Rep/bazaar-radar.git bazaar-radar serve --host 127.0.0.1 --port 8088
# Open http://127.0.0.1:8088/linter in your browser — paste JSON or upload a feed!
```

---

### 3. For Product, SEO, GEO/AEO & Marketing Teams
*Cut through noisy blogs and advertorials to find real buyer demand in seconds.*

- **30-Day Multi-Source Research + Anti-Slop:** Gathers recent public signals across RSS, web pages, and YouTube transcripts, collapses near-duplicate advertorials into a single penalized cluster, and surfaces genuine buyer complaints and caveats.
- **Low-Engagement / High-Severity Alert Lane:** Critical market, tariff, compliance, or outage alerts bypass popularity ranking so urgent signals never get buried under viral fluff.
- **Actionable Feed Diagnostics:** Run `bazaar-radar lint` in CI/CD with `--fail-on-error` to block broken catalog feeds before they hurt search rankings or AI answer-engine citations.

```bash
# Run deterministic feed audit in CI (exits with code 2 on errors)
uvx --from git+https://github.com/AvidGroup-Rep/bazaar-radar.git bazaar-radar lint feed.json --lang en --fail-on-error

# Run 30-day multi-source anti-slop research on public RSS feeds
uvx --from git+https://github.com/AvidGroup-Rep/bazaar-radar.git bazaar-radar research "65W GaN USB-C charger" --rss https://example.com/feed.xml --lang en
```

---

### 4. For Developers, AI Engineers & Open-Source Builders
*Plug-and-play Agent Skill, `UCP-over-MCP` server, Hexagonal plugin architecture, and zero-bloat Python 3.12+ codebase.*

#### System Architecture
```mermaid
flowchart LR
  IN["User Query / Merchant Feed / URLs"] --> NORM["1. Normalizer\n(Unicode/BiDi + O(n) Aho-Corasick + Exact Decimal Currency)"]
  NORM --> EV["2. Evidence & Research\n(Fail-Closed SSRF + robots.txt + SimHash/MinHashLSH + NetworkX Review Rings)"]
  EV --> REC["3. Verifier & Linter\n(W3C PROV-O + Ed25519 Signed Receipts + 10x Outlier + JIT JSON-LD Parity)"]
  REC --> MEM["4. Bounded Learning Brain (<= 100 MB)\n(48h Ephemeral TTL + O(1) Bayesian Trust + 500k LRU Slop + Quorum>=5 + DSPy)"]
  REC --> REG["5. Counterfactual Regret\n(Buy-Now vs Wait + Post-Purchase Shadow Guard)"]
  MEM --> IFACE["6. Interfaces\n(Typer CLI · FastAPI /linter · /.well-known/ucp · 7 MIOU-Safe MCP Tools)"]
  REG --> IFACE
```

#### Honest Comparison vs. Alternatives

| Capability | Bazaar Radar (Apache-2.0) | Unofficial Scrapers / Cookie MCPs | Raw LLM Wrappers |
| :--- | :---: | :---: | :---: |
| **Security (`MIOU-Safe-v1`, zero browser cookies)** | Yes (CI-enforced) | Often reads local cookies | N/A |
| **Fail-closed SSRF guard across every redirect** | Yes (`SSRFGuard`) | Rarely | No |
| **Exact `IRT`/`IRR`/`USD`/`EUR` math (`Decimal`)** | Yes (Hypothesis-proven) | Brittle regex | Hallucination-prone |
| **10x currency-scale outlier feed detection** | Yes (category median) | No | Unreliable |
| **Anti-slop `SimHash` + `MinHashLSH` + Review Rings** | Yes (`2.75 ms` / 20 docs) | No | Expensive tokens |
| **Cryptographic `W3C PROV-O` `Ed25519` receipts** | Yes (`0.19 ms` sign+verify) | No | No |
| **Self-improving memory with `< 100 MB` hard cap** | Yes (`48h` TTL + `Quorum>=5`) | Unbounded logs | Stateless |
| **Zero-bias ranking (immune to sponsored flags)** | Yes (50-case regression gate) | No | Prompt-injectable |

---

## Install as an Agent Skill (Antigravity / Codex / Claude Code / Cursor / Gemini CLI)

Bazaar Radar ships with the open **Agent Skills** specification in both `.agents/skills/bazaar-radar/SKILL.md` and `skills/bazaar-radar/SKILL.md`, with locale packs bundled directly inside the Python wheel so it runs cleanly from **any** workspace.

### Option A: One-Command Universal Skill Install (`skills.sh`)
```bash
npx skills add AvidGroup-Rep/bazaar-radar
```

### Option B: Install the Global CLI & MCP Binary (`uv`)
```bash
# Install once globally (no local clone needed)
uv tool install git+https://github.com/AvidGroup-Rep/bazaar-radar.git

# Verify from any directory
bazaar-radar normalize "Fast charge Type-C powerbank under $49.99" --lang en
```

### Option C: Manual Skill Placement
Copy `skills/bazaar-radar/` into your agent's skills folder:
- **Google Antigravity / OpenAI Codex / Cursor (Workspace):** `<your-project>/.agents/skills/bazaar-radar/`
- **Google Antigravity / Codex (Global):** `~/.agents/skills/bazaar-radar/`
- **Claude Code (Global):** `~/.claude/skills/bazaar-radar/`

---

## Copy-Paste MCP Server Configurations (`MIOU-Safe-v1`)

Bazaar Radar exposes **7 strictly annotated MCP tools** (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`, `inputSchema`, `outputSchema`) plus `GET /.well-known/ucp`.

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

### Cursor (`.cursor/mcp.json` — Streamable HTTP or TypeScript v2 Bridge)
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

### All 7 MCP Tools
| Tool | `readOnlyHint` | `openWorldHint` | Purpose |
| :--- | :---: | :---: | :--- |
| `bazaar_normalize_query` | `true` | `false` | Unicode/BiDi normalization + Aho-Corasick synonyms + exact currency parse |
| `bazaar_research_market` | `true` | `true` | 30-day multi-source research + anti-slop dedup + Alert Lane |
| `bazaar_lint_feed` | `true` | `true` | 10x outlier, missing required specs, vague claims, freshness TTL |
| `bazaar_verify_offer_evidence` | `true` | `true` | `W3C PROV-O` reconciliation + `Ed25519`-signed `SignedDecisionReceipt` |
| `bazaar_assess_regret` | `true` | `false` | Deterministic 30-day counterfactual buy-now vs wait-for-drop verdict |
| `bazaar_catalog_search` | `true` | `false` | Open-core search via registered `ICatalogProvider` plugin |
| `bazaar_create_checkout_link` | `false` | `false` | Idempotent checkout URL via `ICatalogProvider` (zero auto-charging) |

---

## Real CLI Output Examples

### Query Normalization (`en` & `fa`)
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

### Merchant Feed Linter (`fa`)
```bash
uv run bazaar-radar lint tests/fixtures/sample_feed_fa.json --lang fa
```
```text
                  گزارش بررسی کیفیت فید فروشنده — بازار رادار
┌──────────┬──────────┬───────────────────────────┬────────────────────────────────────────┐
│ Item ID  │ Severity │ Code                      │ Message                                │
├──────────┼──────────┼───────────────────────────┼────────────────────────────────────────┤
│ fa-chg-2 │ error    │ CURRENCY_SCALE_MISMATCH_… │ قیمت حدود ۱۰ برابر با میانه دسته‌بندی… │
│ fa-chg-2 │ error    │ MISSING_REQUIRED_SPEC     │ مشخصه فنی الزامی دسته‌بندی وارد نشده…  │
│ fa-chg-2 │ warning  │ VAGUE_CLAIM_WITHOUT_SPEC  │ عبارت مبهم «فست شارژ» بدون ذکر wattage │
└──────────┴──────────┴───────────────────────────┴────────────────────────────────────────┘
```

---

## Verified Performance & Storage Benchmarks

Measured offline on Python 3.12 (`uv run pytest tests/benchmarks/test_storage_ceiling.py`):

| Hot Path / Storage Gate | Measured Result (p95) | Hard Budget | Status |
| :--- | :---: | :---: | :---: |
| Query normalization + exact currency parse | **`0.28 ms`** | `< 2.0 ms` | PASS |
| Anti-slop `SimHash` + `MinHashLSH` (20-doc batch) | **`2.75 ms`** | `< 5.0 ms` | PASS |
| Bayesian seller trust update (`O(1)` per `seller_key`) | **`0.003 ms`** | `< 1.0 ms` | PASS |
| `Ed25519` canonical receipt sign + verify | **`0.19 ms`** | `< 1.0 ms` | PASS |
| Deterministic lint of 100-item merchant feed | **`1.05 ms`** | `< 120.0 ms` | PASS |
| Cross-site product entity signature (`extract_entity_signature`) | **`0.018 ms`** | `< 0.5 ms` | PASS |
| Streaming single-offer quarantine gate (`lint_single_offer`) | **`0.0027 ms`** | `< 0.05 ms` | PASS |
| Category-partitioned 20-review pre-filter (`prefilter_for_distillation`) | **`0.55 ms`** | `< 2.0 ms` | PASS |
| Experience-density review scorer + 60-90d fake-discount + Total Landed Cost | **`< 0.05 ms`** | `< 0.5 ms` | PASS |
| Compact brain storage (10M simulated annual events) | **`< 50 MB`** | `< 100 MB` | PASS |

### Lean Single-Server Production Primitives (Zero Extra Infrastructure)
- **Co-Located In-Process Mode:** Import `bazaar_radar` directly inside your FastAPI/Taskiq workers (`0 ms` network hop, `< 10 MB` default per-worker `CategoryPartitionedSlopFilter` ceiling) — only run `bazaar-radar serve` if exposing `/linter` or external MCP.
- **LLM & Crawl Cost Guards:** `score_review_experience_density` (drops fluff-only shipping praise before LLM), `build_canonical_cache_key` (64-byte Redis key collapsing equivalent colloquial queries), `DomainLayoutDriftGuard` (`O(1)` broken-template breaker), `compute_adaptive_recrawl_hours` (AIMD interval), `detect_fake_discount` (60–90d pre-sale markup), and `calculate_total_landed_cost` (exact price + shipping + installment fee).

---

## Extending Without Forking (Locale Packs, Official Connectors & Private Plugins)

1. **Add a New Language Pack in < 30 Minutes:** Add 5 schema-validated files under `locales/<lang>/` (`messages.yaml`, `synonyms.json`, `currency_rules.yaml`, `slop_patterns.yaml`, `category_specs.yaml`) and run `uv run pytest tests/unit/test_locale_packs.py`. See [ADD_NEW_LOCALE.md](docs/i18n/ADD_NEW_LOCALE.md).
2. **Official Opt-In Commerce Connectors, 1-Click WooCommerce Plugin & External MCP Bridge (`bazaar_radar.connectors`):**
   - **1-Click WordPress Plugin (`packages/woocommerce-plugin/`):** Drop-in `< 20 KB` zero-Composer WooCommerce plugin (HPOS-ready) exposing `/.well-known/ucp`, `/wp-json/bazaar-radar/v1/mcp`, `ETag/304` catalog, built-in 10x currency health check, `ProductGroup` JSON-LD, and opt-in `HMAC-SHA256` price/stock webhooks.
   - **`WooCommerceMcpCatalogAdapter`** (`ICatalogProvider` over `/wp-json/mcp` or `/wp-json/bazaar-radar/v1/mcp`) and **`ShopifyUcpCatalogAdapter`** (`ICatalogProvider` over `/.well-known/ucp` + `/api/ucp/mcp`) let independent stores connect in minutes without brittle scrapers.
   - **`ExternalMcpBridge`** (`ISourceProvider`, **disabled by default**) lets you connect vetted third-party MCP servers (e.g., Exa, Tavily, Firecrawl, Meilisearch) behind **4 fail-closed gates**: explicit `allowed_servers`/`allowed_tools` allowlist, `SSRFGuard` across every redirect hop, `MIOU-Safe` (`readOnlyHint=true`, `destructiveHint=false`), and anti-poisoning text sanitization—keeping the LLM's own tool surface strictly limited to Bazaar Radar's 7 tools (zero tool bloat).
3. **Connect Your Own Marketplace / Geo-SLA / Source Plugins (Open-Core Pattern):** Keep proprietary code in a separate package and register entry points under `[project.entry-points."bazaar_radar.plugins"]`. `bazaar_radar.plugins.discover_plugins()` auto-loads them into FastAPI and MCP with zero edits to core.

---

## Local Development & Verification

```bash
git clone https://github.com/AvidGroup-Rep/bazaar-radar.git
cd bazaar-radar
uv sync --dev

# Run all quality, strict-type, security, golden, and benchmark gates (offline, < 5s)
uv run ruff check .
uv run mypy --strict src tests
uv run bandit -r src -q
uv run pytest -v
```

### Documentation & Exported Schemas
- **Architecture:** [English](docs/i18n/en/architecture.md) · [فارسی](docs/i18n/fa/architecture.md)
- **MCP & UCP Guide:** [English](docs/i18n/en/mcp-guide.md) · [فارسی](docs/i18n/fa/mcp-guide.md)
- **Merchant Feed Linter:** [English](docs/i18n/en/linter-guide.md) · [فارسی](docs/i18n/fa/linter-guide.md)
- **Bounded Self-Improving Brain:** [English](docs/i18n/en/learning-brain.md) · [فارسی](docs/i18n/fa/learning-brain.md)
- **Exported JSON Schemas:** [`docs/schemas/`](docs/schemas/) (`signed_decision_receipt`, `lint_report`, `ucp_manifest`)
- **Security & Contributing:** [SECURITY.md](SECURITY.md) · [CONTRIBUTING.md](CONTRIBUTING.md) · [LICENSE](LICENSE)
