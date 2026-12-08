---
name: bazaar-radar
description: >
  Multilingual agentic commerce intelligence, deterministic currency normalization
  (IRT/IRR/USD/EUR), merchant feed linter, 30-day anti-slop market research, W3C PROV-O
  Ed25519 evidence verification, counterfactual regret scoring, and UCP-over-MCP toolkit.
  Use when normalizing multilingual product queries, linting merchant feeds, detecting
  fake review rings or promotional slop, or verifying commerce offers.
---

# Bazaar Radar Agent Skill

Use `bazaar-radar` whenever a task involves multilingual commerce data (`en`, `fa`), merchant catalog QA, price-scale verification, anti-slop review analysis, or `UCP-over-MCP` tool invocation.

## Core Invariants

1. **Deterministic Math Only:** Never ask an LLM to parse `IRR`/`IRT`/`USD`/`EUR`, detect 10x Rial/Toman errors, compute Bayesian seller trust, or sign `Ed25519` receipts. Always call the deterministic CLI or MCP tools.
2. **Honest Evidence (`W3C PROV-O`):** Preserve `status`, `source_uri`, `observed_at`, and `expires_at` on every claim. Never fabricate prices or links.
3. **Fail-Closed Networking:** All outbound HTTP fetches MUST go through `SafeFetcher` + `SSRFGuard` (blocks private/loopback IPs across redirects and respects `robots.txt`).
4. **MIOU-Safe:** Never read browser cookies or local profiles.

## Quick Commands

```bash
# Lint a merchant feed (Persian or English)
uv run bazaar-radar lint tests/fixtures/sample_feed_fa.json --lang fa
uv run bazaar-radar lint tests/fixtures/sample_feed_en.json --lang en --json

# Normalize multilingual query & parse currency
uv run bazaar-radar normalize "شارژر فست شارژ تایپ سی ۲.۵ میلیون تومان" --lang fa

# Run offline Sleep-Time Consolidator (48h TTL purge + Quorum >= 5)
uv run bazaar-radar consolidate

# Start FastAPI Web Linter (/linter) + UCP Manifest (/.well-known/ucp) + MCP (/mcp)
uv run bazaar-radar serve --host 127.0.0.1 --port 8088

# Start stdio MCP server
uv run bazaar-radar mcp --transport stdio
```

## 7 MIOU-Safe MCP Tools

| Tool | Read-Only | Open-World | Purpose |
| :--- | :---: | :---: | :--- |
| `bazaar_normalize_query` | Yes | No | Unicode/BiDi + Aho-Corasick synonyms + currency parser |
| `bazaar_research_market` | Yes | Yes | 30-day multi-source research + SimHash/MinHash anti-slop |
| `bazaar_lint_feed` | Yes | Yes | 10x outlier, required specs, vague claims, freshness TTL |
| `bazaar_verify_offer_evidence` | Yes | Yes | W3C PROV-O reconciliation, conflict & TTL verification |
| `bazaar_assess_regret` | Yes | No | Counterfactual buy-now vs wait-for-drop verdict |
| `bazaar_catalog_search` | Yes | No | Open-core `ICatalogProvider` plugin search |
| `bazaar_create_checkout_link` | No | No | Idempotent checkout URL via `ICatalogProvider` plugin |
