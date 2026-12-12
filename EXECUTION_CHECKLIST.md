# Bazaar Radar — Phased Execution & Verification Checklist

> **Instructions for Antigravity:** Execute strictly in order (`Phase 0` → `Phase 5`). Do NOT mark any item `[x]` until the corresponding code is implemented and all listed verification commands pass with exit code `0`.

---

## Phase 0: Foundation, Governance & Locale Contracts
- [x] Create `pyproject.toml` (`uv`, Python `3.12+`, `ruff`, `mypy --strict`, `pytest`, `bandit`, `hypothesis`, entry-points group `bazaar_radar.plugins`).
- [x] Implement `src/bazaar_radar/config.py`, `errors.py` (`RFC 9457 ProblemDetails`), `plugins.py` (entry-point discovery), and all 5 `Protocol` interfaces in `src/bazaar_radar/ports/`.
- [x] Create `locales/_schema/` JSON Schemas and complete `locales/en/` & `locales/fa/` packs (`messages.yaml`, `synonyms.json`, `currency_rules.yaml`, `slop_patterns.yaml`, `category_specs.yaml`).
- [x] Write `tests/unit/test_locale_packs.py` validating both `en` and `fa` packs against schemas.
- [x] **Phase 0 Gate Passed:** `uv sync --dev && uv run ruff check . && uv run mypy --strict src tests && uv run pytest tests/unit/test_locale_packs.py tests/security/test_open_core_boundary.py -q`

## Phase 1: Multilingual Normalizer & Deterministic Currency Engine
- [x] Implement `src/bazaar_radar/normalizer/locale_loader.py` (cached & schema-validated).
- [x] Implement `src/bazaar_radar/normalizer/currency.py` (`NormalizedMoney`, deterministic `IRR`/`IRT`/`USD`/`EUR`, Rial↔Toman conversion, multiplier words).
- [x] Implement `src/bazaar_radar/normalizer/engine.py` (Unicode/Persian `ي/ك`/ZWNJ/digits normalization + `O(n)` Aho-Corasick synonym expansion).
- [x] Write `tests/unit/test_normalizer.py` and property-based `tests/unit/test_currency_props.py` (`Hypothesis`).
- [x] **Phase 1 Gate Passed:** `uv run ruff check . && uv run mypy --strict src tests && uv run pytest tests/unit/test_normalizer.py tests/unit/test_currency_props.py -q`

## Phase 2: 30-Day Research, Safe Fetcher, Anti-Slop, Review Rings & Signed `PROV-O` Receipts
- [x] Implement `src/bazaar_radar/evidence/ssrf_guard.py` (fail-closed DNS/IP check blocking all non-global IPs across redirects).
- [x] Implement `src/bazaar_radar/evidence/fetcher.py` (async `httpx`, semaphore, timeouts, `robots.txt`, `trafilatura` fast path).
- [x] Implement `src/bazaar_radar/evidence/anti_slop.py` (64-bit `SimHash` Hamming `<= 4` clustering + `datasketch` `MinHashLSH` + slop penalty) and `review_ring.py` (`NetworkX` burst & template clique detection).
- [x] Implement `src/bazaar_radar/evidence/prov_receipt.py` (`W3C PROV-O`, RFC 8785 canonical JSON, `Ed25519` sign/verify) and `truth_verifier.py` (freshness TTL & conflict detection).
- [x] Implement `src/bazaar_radar/research/` (`orchestrator.py`, `alert_lane.py`, `providers/rss_provider.py`, `providers/web_provider.py`).
- [x] Write offline unit & security tests: `test_ssrf_guard.py`, `test_anti_slop.py`, `test_review_ring.py`, `test_signed_receipt.py`, `test_research.py`.
- [x] **Phase 2 Gate Passed:** `uv run ruff check . && uv run mypy --strict src tests && uv run pytest tests/unit tests/security -q`

## Phase 3: Merchant Feed Linter, CLI & Free BiDi Seller Web UI
- [x] Implement `src/bazaar_radar/linter/models.py`, `rules.py` (IQR 10x currency outlier, missing specs, vague claims, freshness TTL), and `destination_check.py` (JSON-LD `schema.org/Offer` JIT check).
- [x] Implement multilingual `src/bazaar_radar/cli/main.py` (`Typer` + `Rich`: `lint`, `normalize`, `research`, `verify`, `consolidate`, `serve`, `mcp` with `--lang en|fa`).
- [x] Implement `src/bazaar_radar/web_api/app.py` (`/api/v1/lint` + `/linter` zero-friction BiDi RTL/LTR HTML UI).
- [x] Create offline fixtures in `tests/fixtures/` (`sample_feed_fa.json`, `sample_feed_en.json`) and `tests/unit/test_linter.py` + `tests/unit/test_cli_and_web.py`.
- [x] **Phase 3 Gate Passed:** `uv run bazaar-radar lint tests/fixtures/sample_feed_fa.json --lang fa && uv run pytest -q`

## Phase 4: Bounded Self-Improving Memory (`<= 100 MB`) & Counterfactual Regret
- [x] Implement `src/bazaar_radar/memory/sqlite_store.py` (WAL mode), `ephemeral_buffer.py` (48h TTL purge), `bayesian_trust.py` (Beta-Binomial + `H=45d` decay), `rolling_bloom.py` (`500K` LRU cap), `sleep_consolidator.py` (`Quorum >= 5`), and optional `dspy_optimizer.py`.
- [x] Implement `src/bazaar_radar/regret/analyzer.py` and `shadow_guard.py`.
- [x] Write `test_bayesian_trust.py`, `test_anti_poisoning.py`, `test_regret.py`, and `tests/benchmarks/test_storage_ceiling.py` (proving `< 100 MB` under simulated high-scale consolidation + latency budgets).
- [x] **Phase 4 Gate Passed:** `uv run pytest tests/unit tests/security tests/benchmarks -q`

## Phase 5: `UCP-over-MCP` Server, Antigravity Skill, TS Bridge, Golden Suite & Multilingual Docs
- [x] Implement `src/bazaar_radar/mcp_server/ucp_manifest.py` (`GET /.well-known/ucp`) and `server.py` (all 7 `MIOU-Safe` annotated tools on Streamable HTTP stateless JSON + `stdio`).
- [x] Create `.agents/skills/bazaar-radar/SKILL.md` (progressive-disclosure Agent Skill).
- [x] Create `packages/mcp-ts-bridge/` (`@modelcontextprotocol/server` v2 thin wrapper).
- [x] Write `tests/golden/test_50_cases.py` (25 `fa` + 25 `en` + `Zero-Bias` ranking regression test) and `tests/security/test_mcp_miou.py`.
- [x] Create `LICENSE` (Apache-2.0), `Dockerfile` (multi-stage non-root), `SECURITY.md`, `CONTRIBUTING.md`, `README.md` (EN), `README.fa.md` (FA), `docs/i18n/{en,fa,ar,tr}/`, and `docs/i18n/ADD_NEW_LOCALE.md`.
- [x] **Final Release Gate Passed:** `uv run ruff check . && uv run mypy --strict src tests && uv run bandit -r src -q && uv run pytest -q`

---

## Post-Audit Hardening (v0.1.0 Sign-Off)
- [x] **P0.1:** Wired `mcp_server.session_manager.run()` inside FastAPI `lifespan` in `src/bazaar_radar/web_api/app.py` and verified live HTTP `POST /mcp/` (`initialize`, `tools/list`, `tools/call`) in `tests/security/test_mcp_miou.py`.
- [x] **P0.2:** Upgraded `bazaar_verify_offer_evidence` in `src/bazaar_radar/mcp_server/server.py` to return a verified `W3C PROV-O` `SignedDecisionReceipt` (`Ed25519` + `public_key_b64` + reconciled claims).
- [x] **P0.3:** Rebuilt `packages/mcp-ts-bridge/src/index.ts` on `@modelcontextprotocol/server` v2 (`StdioServerTransport`, JSON + SSE decoding) and verified clean `npm run build` (`tsc`).
- [x] **P1.4:** Eliminated event-loop blocking via async DNS (`SSRFGuard.validate_url_async`) and `asyncio.to_thread(trafilatura.extract)` in `SafeFetcher`, added optional `crawl4ai` fallback hook, and updated `USER_AGENT` URL to `https://github.com/AvidGroup-Rep/bazaar-radar`.
- [x] **P1.5:** Wired `discover_plugins()` auto-discovery in `create_app()` and `create_mcp_server()`, and added `--check-destination` CLI flag + `check_destination: bool` API option wired to `destination_check.py`.
- [x] **P1.6:** Implemented deterministic zero-bias `rank_offers()` (`truth_verifier.py`), rewrote `test_zero_bias_ranking_regression()` to flip commercial/sponsored flags on multi-offer lists, and added 3-version JSON artifact retention to `DspyPromptOptimizer`.
- [x] **P1.7:** Guarded `AntiSlopEngine` against duplicate `doc_id` LSH keys, vectorized 64-bit `SimHash` + reused `MinHash` permutations (`20-doc` batch p95 `< 5 ms`), and restored strict `< 1.0 ms` `Ed25519` benchmark assertion.
- [x] **P1.8:** Exported canonical JSON Schemas to `docs/schemas/` (validated in `tests/unit/test_schemas.py`), implemented `YouTubeTranscriptProvider` (`tests/unit/test_youtube_provider.py`), and added `docs/i18n/{en,fa}/learning-brain.md`.
- [x] **P2.9:** Added `.hypothesis/` to `.gitignore` and cleaned cached `.hypothesis/` directory.
- [x] **P2.10:** Elevated `README.md`, `README.fa.md`, `SECURITY.md`, and `docs/i18n/{en,fa}/*.md` with Antigravity/Claude/Cursor MCP configs, comparison tables, and real EN/FA CLI output examples.
- [x] **Post-Audit Sign-Off Gate Passed:** `uv run ruff check . && uv run mypy --strict src tests && uv run bandit -r src -q && uv run pytest -v && (cd packages/mcp-ts-bridge && npm run build)`

---

## Million-Scale Ingestion Gates & Official Connectors (v0.2.0 Sign-Off)
- [x] **M1 (`CanonicalEntityMatcher`):** Implemented zero-LLM cross-site product entity resolution (`extract_entity_signature` + bucketed `MinHashLSH` in `src/bazaar_radar/normalizer/entity_matcher.py`) merging multi-site Persian/English titles in **`0.018 ms`** (`< 0.5 ms` budget).
- [x] **M2 (`lint_single_offer`):** Implemented streaming single-offer quarantine gate (`src/bazaar_radar/linter/rules.py`) catching 10x Rial/Toman mismatches, accessory contamination (`قاب`/`گلس` in device categories), and extreme price outliers in **`0.0027 ms`** (`< 0.05 ms` budget).
- [x] **M3 (`CategoryPartitionedSlopFilter` & `prefilter_for_distillation`):** Implemented 5-slice Pigeonhole `O(1)` category-partitioned 64-bit `SimHash` LRU ring (`src/bazaar_radar/memory/rolling_bloom.py`) + streaming review/FAQ pre-filter (`src/bazaar_radar/evidence/anti_slop.py`) stripping copied reviews & advertorial slop in **`0.55 ms` / 20 reviews** (`< 2.0 ms` budget).
- [x] **M4 (`connectors/`):** Implemented official `WooCommerceMcpCatalogAdapter` (`/wp-json/mcp`), `ShopifyUcpCatalogAdapter` (`/.well-known/ucp` + `/api/ucp/mcp`), and opt-in allowlist-gated `ExternalMcpBridge` (`SSRFGuard` across every redirect hop + `MIOU-Safe` `readOnlyHint`).
- [x] **Million-Scale Release Gate Passed:** `uv run ruff check . && uv run mypy --strict src tests && uv run bandit -r src -q && uv run pytest -q` (**130 passed**)

---

## Single-Server Lean Optimization & Quality Hardening (v0.3.0 Sign-Off)
- [x] **L1 (`score_review_experience_density` + `< 10 MB` per-worker cap):** Added zero-LLM buyer experience density scorer (`evidence/anti_slop.py`) dropping fluff-only shipping praise before LLM distillation and lowered default `CategoryPartitionedSlopFilter` ceiling to `100,000` fingerprints (`< 10 MB` RAM per worker for co-located multi-worker servers).
- [x] **L2 (`detect_fake_discount` & `calculate_total_landed_cost`):** Added 60-90d pre-sale anchor markup detector and exact integer Total Landed Cost calculator in `regret/analyzer.py`.
- [x] **L3 (`DomainLayoutDriftGuard`, `compute_adaptive_recrawl_hours` & `build_canonical_cache_key`):** Added `O(1)` per-domain layout-drift circuit breaker, AIMD recrawl interval scheduler (`linter/rules.py`), and 64-byte Redis canonical query cache key (`normalizer/engine.py`).
- [x] **L4 (100-Case Real Dirty Iranian Market Gate):** Added `tests/golden/test_dirty_iran_market.py` proving 100% precision/recall on messy bilingual cross-site product titles, accessory/10x quarantine, fake Yalda/Black-Friday discounts, and fluff-review filtering.
- [x] **v0.3.0 Public Release Gate Passed:** `uv run ruff check . && uv run mypy --strict src tests && uv run bandit -r src -q && uv run pytest -q` + `test_open_core_boundary.py` + `uv build`

---

## Zero-API Search, HTTP/2 Resilient Fetcher & Multi-Format Structured Extraction (v0.7.0 Sign-Off)
- [x] **S1 (`SafeFetcher` HTTP/2 Engine, Singleflight & Anti-Bot Cooldown):** Upgraded `src/bazaar_radar/evidence/fetcher.py` with persistent loop-safe `httpx` HTTP/2 connection pooling, `400 KB` streaming cap + binary MIME rejection, atomic `O(1)` per-domain slot reservation, in-flight Singleflight + bounded 15-minute URL dedup cache (`0.027 ms` cache hit), `0.00 ms` protective domain cooldown on `429` / double `403` / CAPTCHA pages (never bypassing challenges), table-preserving `trafilatura` Markdown, and opt-in `r.jina.ai` JS fallback (`tests/unit/test_fetcher_v2.py`).
- [x] **S2 (`MetaSearchSourceProvider` & Pure-Python `bm25_prune_markdown`):** Implemented zero-API web search (`src/bazaar_radar/research/providers/metasearch_provider.py` + `ops/searxng/` sidecar) with local `SearXNG` JSON (`trust_env=False`), opt-in `ddgs` fallback, bounded LRU query cache, `.pdf`/`#fragment`/social filtering, and zero-dependency `bm25_prune_markdown` (`src/bazaar_radar/research/bm25_prune.py`, **`0.43 ms/page`**, ~78% noise reduction while pinning `[Structured Product Data]` and Markdown spec tables) wired to CLI & MCP (`tests/unit/test_bm25_and_metasearch.py`).
- [x] **S3 (`extract_structured_page_data` & Zero-LLM Spec Parity):** Upgraded `src/bazaar_radar/linter/destination_check.py` with single-pass JSON-LD + `lxml.html` Microdata + OpenGraph product/offer/property extraction (**`0.15 ms/page`**), locale-pack zero-LLM spec conflict checks (`DESTINATION_SPEC_MISMATCH`), and batch-safe HTTP `404`/blocked reporting (`tests/unit/test_destination_multiformat.py`).
- [x] **S4 (`OpenFactsClient` Layer-0 Barcode Completion):** Extended `src/bazaar_radar/connectors/open_facts.py` with `open_products_facts` (`world.openproductsfacts.org`), bilingual category auto-routing (`lookup_gtin_auto`), dummy/in-store scale barcode filtering (`is_globally_routable_gtin`), and `--check-open-facts` GTIN brand parity (`tests/unit/test_open_facts_v2.py`).
- [x] **v0.7.0 Release & Live E2E Gate Passed:** `uv run ruff check . && uv run mypy --strict src tests && uv run bandit -r src -q && uv run pytest -q` (**178 passed in 7.46s**) + live HTTP/2 & OpenFacts E2E benchmark.
