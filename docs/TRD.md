# Bazaar Radar — Master Technical Specification (Public Open-Core TRD v2.0)

**Project:** `bazaar-radar` (Apache-2.0 Open-Core)  
**Target:** Multilingual Agentic Commerce Intelligence, Anti-Slop Verification, Merchant Feed Linter, Bounded Self-Improving Memory (`<= 100 MB`), Counterfactual Regret Analysis, and `UCP-over-MCP` (`MIOU-Safe`) Toolkit.  
**Execution Mode:** Agent-executable specification for **Google Antigravity** (Phases `0` → `5`).

---

## 1. Architectural Philosophy & Boundaries

- **Public Open-Core vs. Private Extensions:** `bazaar-radar` provides a complete, standalone, language-agnostic open-source engine with official `en` (English) and `fa` (Persian) locale packs. Proprietary marketplace catalogs, internal geo-routing servers, CRM ticket bridges, and commercial SEO pipelines connect strictly via **Hexagonal Ports** (`src/bazaar_radar/ports/`) and Python entry points (`[project.entry-points."bazaar_radar.plugins"]`) in external private packages.
- **Deterministic First, LLM Last:** Currency normalization, IQR 10x price-scale outlier detection, live destination price diffing, 64-bit SimHash / MinHash LSH anti-slop deduplication, Bayesian Beta-Binomial seller trust decay, counterfactual regret math, and `Ed25519` receipt signing MUST be deterministic Python. LLMs are optional and used only via `ILlmRouter` for nuanced natural-language synthesis or weekly `DSPy` prompt calibration.
- **Bounded Storage Invariant:** Total disk footprint of the self-improving memory engine MUST stay under **100 MB** even after simulating **10 million annual events** (48-hour ephemeral raw buffer + `O(1)` Bayesian seller records + capped `500,000`-entry LRU SimHash table + compact versioned locale JSON/YAML files).

---

## 2. Technology Stack

| Layer | Technology | Rationale |
| :--- | :--- | :--- |
| **Runtime & Packaging** | Python `3.12+` + **`uv`** (`uv.lock`) | Native AI/NLP/graph ecosystem, sub-2s deterministic installs, `uvx bazaar-radar` DX |
| **Models & Validation** | `Pydantic v2.10+` (`strict=True, frozen=True`), `pydantic-settings` | Rust-backed validation (>50k models/s), strict DTO boundaries |
| **Async Networking** | `httpx[http2]`, `asyncio.Semaphore`, `tenacity` | Non-blocking I/O with explicit connect/read timeouts and backpressure |
| **Extraction & Anti-Slop** | `trafilatura` (fast path `<150ms`), optional `crawl4ai`, `datasketch`, `networkx`, `pyahocorasick` | Fast clean text extraction, MinHash LSH / 64-bit SimHash, fake review ring graph analysis, `O(n)` synonym matching |
| **Compact Storage** | `SQLite 3 WAL` (`aiosqlite`) default; `PostgreSQL 16` (`asyncpg`) optional via `ICompactMemoryStore` | Zero-config OSS local mode + seamless production scaling |
| **Self-Improvement & Crypto** | `dspy-ai` (optional extra `[dspy]`), `cryptography` (`Ed25519`) | Automated prompt optimization gated by 50-case golden suite + cryptographic `W3C PROV-O` receipts |
| **Interfaces** | `Typer` + `Rich` (CLI), `FastAPI` (API + free BiDi Web Linter), `mcp` Python SDK (`Streamable HTTP` + `stdio`) + optional `packages/mcp-ts-bridge` (`@modelcontextprotocol/server` v2) | Universal adoption across CLI, sellers (Web UI), and AI agents (Antigravity, Claude, Cursor, Gemini) |
| **Quality & Security** | `ruff`, `mypy --strict`, `pytest`, `pytest-asyncio`, `hypothesis`, `pytest-benchmark`, `bandit`, `gitleaks` | Automated regression, property-based currency proofs, and `MIOU-Safe` enforcement |

---

## 3. Target Repository Layout (`bazaar-radar`)

```text
bazaar-radar/
├── AGENTS.md
├── EXECUTION_CHECKLIST.md
├── README.md                          # English primary README (links to fa/ar/tr)
├── README.fa.md                       # Complete Persian RTL README
├── SECURITY.md                        # MIOU-Safe audit, SSRF policy, disclosure rules
├── CONTRIBUTING.md                    # How to add a locale pack or source provider without forking
├── LICENSE                            # Apache-2.0
├── Dockerfile                         # Multi-stage non-root python:3.12-slim + uv
├── pyproject.toml
├── .env.example
├── .gitleaks.toml
├── .github/workflows/ci.yml
├── .agents/
│   ├── rules/
│   │   ├── core-invariants.md
│   │   └── no-overengineering.md
│   └── skills/
│       └── bazaar-radar/
│           └── SKILL.md               # Progressive-disclosure Agent Skill (Antigravity/Claude/Cursor)
├── docs/
│   ├── TRD.md                         # This specification
│   ├── i18n/
│   │   ├── ADD_NEW_LOCALE.md
│   │   ├── en/                        # architecture.md, mcp-guide.md, linter-guide.md
│   │   ├── fa/                        # architecture.md, mcp-guide.md, linter-guide.md
│   │   ├── ar/README.md               # Starter template
│   │   └── tr/README.md               # Starter template
│   └── schemas/                       # Exported JSON Schemas (PROV-O Receipt, UCP Manifest, LintReport)
├── locales/
│   ├── _schema/                       # JSON Schemas validating all 5 locale files
│   ├── en/                            # messages.yaml, synonyms.json, currency_rules.yaml, slop_patterns.yaml, category_specs.yaml
│   └── fa/                            # messages.yaml, synonyms.json, currency_rules.yaml, slop_patterns.yaml, category_specs.yaml
├── src/bazaar_radar/
│   ├── __init__.py
│   ├── config.py
│   ├── errors.py                      # RFC 9457 ProblemDetails with actionable next_step
│   ├── plugins.py                     # Entry-point discovery ("bazaar_radar.plugins")
│   ├── ports/
│   │   ├── catalog_port.py            # ICatalogProvider
│   │   ├── geo_sla_port.py            # IGeoSlaProvider
│   │   ├── source_port.py             # ISourceProvider
│   │   ├── llm_port.py                # ILlmRouter
│   │   └── storage_port.py            # ICompactMemoryStore
│   ├── normalizer/
│   │   ├── engine.py                  # Unicode/BiDi normalization + Aho-Corasick synonyms
│   │   ├── currency.py                # Deterministic IRR/IRT/USD/EUR parser
│   │   └── locale_loader.py           # Schema-validated, lru_cache locale pack loader
│   ├── research/
│   │   ├── orchestrator.py            # Parallel multi-source 30-day collector + merger
│   │   ├── alert_lane.py              # Low-engagement/high-severity alert classifier
│   │   └── providers/                 # rss_provider.py, web_provider.py
│   ├── evidence/
│   │   ├── ssrf_guard.py              # Fail-closed DNS/IP validator on every hop
│   │   ├── fetcher.py                 # Async Safe Fetcher + robots.txt + per-domain limiter + trafilatura
│   │   ├── anti_slop.py               # 64-bit SimHash + datasketch MinHashLSH deduplication & scoring
│   │   ├── review_ring.py             # NetworkX behavioral burst & template clique detector
│   │   ├── prov_receipt.py            # W3C PROV-O receipt + RFC 8785 canonical JSON + Ed25519 sign/verify
│   │   └── truth_verifier.py          # Multi-source evidence reconciliation & freshness TTL checks
│   ├── linter/
│   │   ├── models.py                  # FeedItemInput, LintIssue, LintReport
│   │   ├── rules.py                   # 10x currency outlier (IQR/median), missing specs, vague terms, freshness
│   │   └── destination_check.py       # Live JSON-LD schema.org/Offer destination truth check (JIT)
│   ├── memory/
│   │   ├── sqlite_store.py            # SQLite WAL implementation of ICompactMemoryStore
│   │   ├── ephemeral_buffer.py        # 48h TTL raw event buffer & hard purge
│   │   ├── bayesian_trust.py          # O(1) Beta-Binomial seller trust with exponential decay (H=45d)
│   │   ├── rolling_bloom.py           # Capped 500k-row LRU 64-bit SimHash fingerprint store (~20MB max)
│   │   ├── sleep_consolidator.py      # Offline Sleep-Time worker (Quorum >= 5 anti-poisoning)
│   │   └── dspy_optimizer.py          # Optional DSPy optimizer gated by Golden Calibration Suite
│   ├── regret/
│   │   ├── analyzer.py                # Deterministic Counterfactual Regret ("buy now vs wait")
│   │   └── shadow_guard.py            # Post-purchase drop/better-match alert evaluator
│   ├── mcp_server/
│   │   ├── server.py                  # 7 MIOU-Safe tools (Streamable HTTP stateless JSON + stdio)
│   │   └── ucp_manifest.py            # GET /.well-known/ucp manifest builder
│   ├── web_api/
│   │   ├── app.py                     # FastAPI app mounting /mcp, /.well-known/ucp, /api/v1/lint, /linter
│   │   └── static/index.html          # Minimal BiDi (RTL/LTR) zero-friction seller feed linter web UI
│   └── cli/
│       └── main.py                    # Typer CLI: lint | normalize | research | verify | consolidate | serve | mcp
├── packages/
│   └── mcp-ts-bridge/                 # Thin @modelcontextprotocol/server v2 stdio/HTTP bridge for npx
└── tests/
    ├── fixtures/                      # Offline sample feeds (en/fa), HTML pages, synthetic reviews
    ├── unit/
    ├── security/
    ├── golden/                        # 50 multilingual cases (en + fa) + Zero-Bias regression test
    └── benchmarks/                    # Latency (<2ms/<5ms) + Storage ceiling (<100MB @ 10M events)
```

---

## 4. Module Specifications & Contracts

### 4.1 Hexagonal Ports (`src/bazaar_radar/ports/`)

```python
from typing import Any, Protocol
from bazaar_radar.normalizer.currency import NormalizedMoney

class ISourceProvider(Protocol):
    @property
    def provider_id(self) -> str: ...
    @property
    def supported_locales(self) -> frozenset[str]: ...
    async def fetch_recent(
        self, query: str, locale: str, window_days: int = 30, limit: int = 15
    ) -> list[dict[str, Any]]: ...

class ICatalogProvider(Protocol):
    @property
    def marketplace_id(self) -> str: ...
    async def search_offers(
        self, normalized_query: str, max_price: NormalizedMoney | None, limit: int = 10
    ) -> list[dict[str, Any]]: ...
    async def get_live_offer(self, seller_key: str, variant_id: str) -> dict[str, Any] | None: ...
    async def create_checkout_link(self, seller_key: str, variant_id: str, qty: int = 1) -> str: ...

class IGeoSlaProvider(Protocol):
    async def estimate_delivery_sla(
        self, origin_city: str, dest_city: str, dest_district: str | None = None
    ) -> dict[str, Any]: ...

class ILlmRouter(Protocol):
    async def complete_structured(
        self, tier: str, prompt: str, schema: type[Any], max_tokens: int = 1024
    ) -> Any: ...
```

### 4.2 Core Domain DTOs (`Pydantic v2`, `strict=True, frozen=True`)

- **`NormalizedMoney`**: `amount_minor: int (>=0)`, `currency: CurrencyCode (IRT|IRR|USD|EUR)`, `original_text: str`, `was_converted_from_rial: bool`, `confidence: float [0,1]`.
- **`EvidenceClaim` (`W3C PROV-O`)**: `claim_key: str`, `claim_label_i18n: dict[str, str]`, `status: Literal["verified_by_manufacturer", "seller_claimed", "geo_verified", "conflicting", "unknown"]`, `source_uri: HttpUrl | None`, `observed_at: datetime`, `expires_at: datetime | None`, `confidence: float [0,1]`.
- **`SignedDecisionReceipt`**: `receipt_version: Literal["1.0.0"]`, `receipt_id: str`, `locale: str`, `seller_key: str`, `variant_id: str`, `price: NormalizedMoney`, `claims: list[EvidenceClaim]`, `why_not: list[str]`, `commercial_disclosure: dict[str, bool | str]`, `checked_at: datetime`, `signature_alg: Literal["Ed25519"]`, `signature_b64: str`.
- **`ProblemDetails` (`RFC 9457`)**: `type: str`, `title: str`, `status: int`, `detail: str`, `next_step: str`.

### 4.3 Normalizer & Locale Packs (`locales/{en,fa}/`)

Each locale folder MUST contain 5 schema-validated files:
1. `messages.yaml` — localized CLI/API/linter user-facing strings.
2. `synonyms.json` — colloquial-to-canonical term pairs (loaded into an Aho-Corasick automaton for `O(n)` matching).
3. `currency_rules.yaml` — unit aliases, multipliers (`میلیون`→`1_000_000`, `k`→`1_000`), default currency (`IRT` for `fa`, `USD` for `en`), and `rial_to_toman_divisor: 10`.
4. `slop_patterns.yaml` — regex/phrase signals of promotional advertorials & AI-generated boilerplate.
5. `category_specs.yaml` — required numeric/enum specs, vague phrases to penalize (e.g. `"فست شارژ"` without `wattage_w`), and expected price bands.

### 4.4 Safe Fetcher, Anti-Slop & Fake Review Ring Detection

- **`SSRFGuard`**: Resolve host via `socket.getaddrinfo`, reject if ANY resolved IP has `not ip.is_global` (loopback, private, link-local, multicast, reserved). Enforce on every redirect hop (`max_redirects=3`).
- **`Anti-Slop`**:
  - Compute 64-bit `SimHash` on 3-word normalized shingles. Documents with `hamming_distance(h1, h2) <= 4` collapse into a single cluster (max weight `1.0`; penalized to `0.15` if matching `slop_patterns.yaml` with zero negative/caveat signals).
  - Use `datasketch.MinHashLSH(threshold=0.75, num_perm=64)` for batch review deduplication.
- **`ReviewRingDetector`**: Build lightweight in-memory `NetworkX` bipartite graph (`reviewer` ↔ `product`/`seller`); flag burst anomalies (`24h 5-star z_score > 3.0`) and template cliques (`Jaccard >= 0.75`).

### 4.5 Merchant Feed Linter (`linter/`)

- **10x Currency Scale Outlier**: Within any category with `>= 5` items, compute median price `M`. Flag `CURRENCY_SCALE_MISMATCH_10X` (`severity="error"`) when `0.08*M <= price <= 0.13*M` or `8.0*M <= price <= 13.0*M`.
- **Category Spec Completeness**: Compare each item's attributes against `locales/{lang}/category_specs.yaml`; flag missing required numeric/enum specs (`MISSING_REQUIRED_SPEC`) and vague claims (`VAGUE_CLAIM_WITHOUT_SPEC`).
- **Freshness TTL**: Flag offers whose `observed_at` exceeds configurable `max_price_age_hours` (default `24h`).
- **Destination Truth JIT (`destination_check.py`)**: Fetch live product URL via `SafeFetcher`, parse JSON-LD `schema.org/Product` & `Offer`, compare price and availability against feed (`DESTINATION_PRICE_DRIFT`, `OUT_OF_STOCK_MISMATCH`).

### 4.6 Bounded Self-Improving Memory (`memory/`)

- **Bayesian Beta-Binomial Seller Trust (`H = 45` days half-life):**
  - $\lambda = 2^{-\Delta d / 45}$
  - $\alpha_{\text{new}} = \max(2.0, \lambda \cdot \alpha_{\text{old}}) + w_{\text{match}}$ ($w_{\text{match}} = 1.0$)
  - $\beta_{\text{new}} = \max(2.0, \lambda \cdot \beta_{\text{old}}) + w_{\text{mismatch}}$ ($w_{\text{mismatch}} = 2.5$)
  - $\text{TruthScore} = \alpha_{\text{new}} / (\alpha_{\text{new}} + \beta_{\text{new}})$
- **SQLite WAL / PostgreSQL Compact Schema:**
  - `ephemeral_events` (`TTL = 48h`, indexed on `expires_at`, hard-purged by `Sleep-Time Consolidator`, zero PII — only one-way `actor_hash`).
  - `seller_trust_compact` (`seller_key PRIMARY KEY`, `alpha_verified`, `beta_mismatch`, `total_checks`, `last_consolidated_at`).
  - `slop_fingerprints` (`simhash_64 PRIMARY KEY`, `locale`, `seen_domains`, `last_seen_at`, hard-capped at `500,000` rows via LRU eviction).
  - `learned_synonym_candidates` (`locale`, `colloquial_term`, `canonical_term`, `distinct_actors`, `status`, promoted ONLY when `distinct_actors >= 5`).

### 4.7 Counterfactual Regret & Shadow Guard (`regret/`)

- **`RegretAnalyzer`**: Deterministic scoring over compact 30-day price summary (`min_30d`, `median_30d`, `current_price`, `std_dev_30d`, `active_sellers_count`) outputting `buy_now_score ∈ [0,1]` and verdict (`buy_now | wait_for_drop | high_depletion_risk | insufficient_history`).
- **`ShadowGuard`**: Evaluates post-purchase price/offer snapshots within user's consented return/cancellation window (`window_hours`, default `48h`) and emits `ShadowAlertEvent` when price drops `>= 7%` or a higher-truth verified match appears.

### 4.8 `UCP-over-MCP` Server & Manifest (`mcp_server/`)

- **Discovery Manifest (`GET /.well-known/ucp`):** Advertises `ucp_version: "2026-01"`, `supported_locales: ["en", "fa"]`, `mcp_streamable_http` endpoint `/mcp` (`stateless_json: true`, `security_profile: "MIOU-Safe-v1"`), and all 7 capabilities.
- **7 Standard MCP Tools (all with strict input/output Pydantic schemas + annotations):**
  1. `bazaar_normalize_query` (`readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False`)
  2. `bazaar_research_market` (`readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=True`)
  3. `bazaar_lint_feed` (`readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=True`)
  4. `bazaar_verify_offer_evidence` (`readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=True`)
  5. `bazaar_assess_regret` (`readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False`)
  6. `bazaar_catalog_search` (`readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False`)
  7. `bazaar_create_checkout_link` (`readOnlyHint=False, destructiveHint=False, idempotentHint=True, openWorldHint=False`)

---

## 5. Performance & Storage Budgets (Mandatory Benchmark Gates)

| Metric | Hard Ceiling |
| :--- | :--- |
| Query normalization + currency parse | `p95 < 2 ms` |
| Anti-slop SimHash + LSH lookup | `p95 < 5 ms` |
| Bayesian seller trust update | `p95 < 1 ms` |
| `Ed25519` receipt sign + verify | `p95 < 1 ms` |
| Deterministic lint of 100-item feed | `p95 < 120 ms` |
| Compact brain disk usage (10M simulated events/yr) | `< 50 MB` (hard fail at `>= 100 MB`) |
| Offline full test suite runtime | `< 15 s` |
