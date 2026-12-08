# Bazaar Radar Architecture (`en`)

Bazaar Radar is designed around **Hexagonal (Ports & Adapters) Open-Core Isolation**, **Deterministic-First Commerce Verification**, and **Bounded Self-Improving Memory (`<= 100 MB`)**.

## High-Level Component Flow

```mermaid
flowchart TB
  subgraph INTERFACES["External Interfaces"]
    CLI["Typer CLI (bazaar-radar)"]
    WEB["FastAPI Web Linter (/linter, /api/v1/lint)"]
    MCP["UCP-over-MCP (/mcp/, /.well-known/ucp, stdio)"]
  end

  subgraph CORE["Deterministic Open-Core Engine (src/bazaar_radar/)"]
    NORM["normalizer/\nUnicode/BiDi + Aho-Corasick + Exact Decimal Currency"]
    RES["research/\n30-Day Multi-Source Orchestrator + Alert Lane"]
    EV["evidence/\nSSRFGuard + SafeFetcher + SimHash/MinHashLSH + NetworkX + Ed25519 PROV-O"]
    LINT["linter/\n10x Outlier + Category Specs + Freshness TTL + JIT JSON-LD Parity"]
    MEM["memory/\nSQLite WAL (48h TTL + O(1) Bayesian Trust + 500k LRU Slop + Quorum>=5 + DSPy)"]
    REG["regret/\n30-Day Counterfactual Regret + Post-Purchase Shadow Guard"]
  end

  subgraph PORTS["Hexagonal Ports (typing.Protocol) & Entry Points"]
    P1["ISourceProvider"]
    P2["ICatalogProvider"]
    P3["IGeoSlaProvider"]
    P4["ILlmRouter"]
    P5["ICompactMemoryStore"]
  end

  CLI --> CORE
  WEB --> CORE
  MCP --> CORE
  CORE --> PORTS
```

## Design Invariants

1. **Zero Proprietary Coupling:** Core modules never import external marketplace code. Commercial adapters register externally via Python entry points under `[project.entry-points."bazaar_radar.plugins"]` and are loaded safely by `plugins.py` (`discover_plugins()`).
2. **Deterministic Math & Cryptography:** Currency conversion (`IRR`/`IRT`/`USD`/`EUR`), category median 10x outlier checks, Bayesian Beta-Binomial trust updates (`H = 45d`), SimHash/MinHash clustering, counterfactual regret scoring, and `Ed25519` receipt signing never rely on an LLM.
3. **Fail-Closed Network Security:** `SSRFGuard` validates DNS resolution on the initial URL and every HTTP redirect hop (`max_redirects=3`), rejecting non-global/loopback/RFC1918/IPv4-mapped IPv6 addresses. `SafeFetcher` enforces `robots.txt`, per-domain throttling, and offloads DNS/HTML extraction off the `asyncio` event loop.
4. **Data Freshness Lifecycle:**
   - Ephemeral raw events: `48h` hard TTL purge (`ephemeral_events`).
   - Offer prices & stock: short TTL (default `24h`) + JIT destination JSON-LD verification.
   - Technical claims: versioned `W3C PROV-O` `EvidenceClaim` with explicit `observed_at` & `expires_at`.
   - Market research trends: 30-day window paired with long-term seller/category priors.
5. **Multilingual Locale Packs:** All language-specific rules (`messages.yaml`, `synonyms.json`, `currency_rules.yaml`, `slop_patterns.yaml`, `category_specs.yaml`) live in `locales/<lang>/` and are bundled inside wheels as `bazaar_radar/_locales/` for zero-clone `uvx` execution.
