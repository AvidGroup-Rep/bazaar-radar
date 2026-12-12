# Bazaar Radar Architecture (`v0.7.0`)

Bazaar Radar is organized around one rule: **deterministic math and structured checks run first (under 5 ms, zero LLM API keys), and your host LLM only handles reasoning.**

## Core Pipeline

```mermaid
flowchart LR
  IN["Query · Feed · Barcode · URLs"] --> NORM["1. Normalizer & Identity\nBiDi · Synonyms · Decimal Money · GS1/GTIN · Spec-Veto ER"]
  NORM --> EV["2. Evidence & Safety\nSSRFGuard · Anti-Slop · Review Rings · Authenticity · Compatibility"]
  EV --> VER["3. Verifier, Dual Linter & SEO/GEO\nGoogle UCP + OpenAI ACP · SEO/GEO · PROV-O + Ed25519 · AP2 Mandate"]
  VER --> MEM["4. Learning Brain\nWITHOUT ROWID SQLite · O(1) Bayesian Trust · 2KB LogQuantileSketch"]
  VER --> REG["5. Regret & Value\nBuy-Now vs Wait · 60-90d Fake Discount · Unit-Price · Shadow Guard"]
  MEM --> OUT["6. Interfaces\nPython Library · CLI · /linter UI · 9 MCP Tools · WooCommerce v0.6"]
  REG --> OUT
```

## Module Map (`src/bazaar_radar/`)

| Layer | Key Modules | Responsibility | Hot-Path Budget |
| :--- | :--- | :--- | :---: |
| **Normalizer & Identity** | `normalizer/engine.py`, `currency.py`, `entity_matcher.py`, `gs1.py`, `compatibility.py` | Unicode/BiDi cleanup, `O(n)` Aho-Corasick synonyms, exact `Decimal` currency, **Spec-Veto Entity Resolution** (`GTIN`/`MPN` + `vol`/`wt`/`pack`/`shade`/`len` vetoes), **GS1 Modulo-10 GTIN** + Digital Link parser, declarative electronics/skincare **Compatibility Rules** | `< 0.5 ms` |
| **Evidence, Fetcher & Research** | `evidence/fetcher.py`, `ssrf_guard.py`, `anti_slop.py`, `review_ring.py`, `authenticity.py`, `research/bm25_prune.py`, `providers/metasearch_provider.py` | Persistent `HTTP/2` `SafeFetcher` (`400 KB` stream cap, Singleflight variant dedup, `0.00 ms` anti-bot cooldown), zero-API `SearXNG`/`ddgs` meta-search, pure-Python `BM25` context pruner (`0.43 ms`), `SimHash + MinHashLSH` dedup, `NetworkX` review rings, `Ed25519` receipts & `AP2` drafts | `< 3.0 ms` |
| **Dual Feed Linter** | `linter/rules.py`, `acp_rules.py`, `destination_check.py` | **Google UCP + OpenAI/Stripe ACP 2026** validation (`spec=ucp\|acp\|both`), 10x/100x price-scale errors, live `JSON-LD + Microdata + OpenGraph` extraction (`0.15 ms`) & zero-LLM spec parity (`DESTINATION_SPEC_MISMATCH`), `DomainLayoutDriftGuard`, `AIMD` recrawl scheduler | `< 1.1 ms` |
| **SEO & GEO (`v0.6.0`)** | `seo/crawler_governance.py`, `url_and_oos.py`, `geo_and_llms.py` | AI crawler `robots.txt` governance, faceted URL bloat guard, OOS equity protection, `Spec-Veto ER` + `MinHashLSH` cannibalization detector, GEO citation readiness score (`0–100`), `/llms.txt` generation & link validation | `< 0.5 ms` |
| **Regret & Value** | `regret/analyzer.py`, `unit_price.py`, `shadow_guard.py` | 30-day buy-now vs. wait, 60–90d pre-sale fake-discount detection, **Unit-Price normalizer & Shrinkflation detector**, Total Landed Cost, post-purchase `ShadowGuard` | `< 0.1 ms` |
| **Connectors & Open-Core** | `connectors/woocommerce_mcp.py`, `shopify_ucp.py`, `open_facts.py`, `external_mcp_bridge.py`, `plugins.py` | Direct MCP/UCP store adapters, opt-in async **Open Beauty, Food & Products Facts** bridge (`lookup_gtin_auto`, in-store scale prefix filter, 512-entry LRU), fail-closed `ExternalMcpBridge`, and `entry_points` plugin discovery | Async / Opt-in |
| **Learning Brain** | `memory/sqlite_store.py`, `bayesian_trust.py`, `price_sketch.py`, `rolling_bloom.py`, `sleep_consolidator.py` | `WITHOUT ROWID` SQLite (under 100 MB default or `StorageLimits.unlimited()`), `O(1)` 45-day half-life Bayesian trust, ~2 KB `LogQuantileSketch`, `Quorum >= 5` anti-poisoning | `< 10 MB` RAM |

## Deployment Modes
1. **Single-Server In-Process Library (Recommended for FastAPI/Taskiq backends):** `pip install bazaar-radar` and import functions directly — zero network latency, zero extra container RAM.
2. **Standalone MCP / Web Server:** `uvx bazaar-radar mcp --transport stdio` for desktop/IDE agents, or `uvx bazaar-radar serve --port 8088` for Streamable HTTP (`/mcp/`, `/.well-known/ucp`) and `/linter`.
