# AGENTS.md — Bazaar Radar Engineering Constitution

This repository (`bazaar-radar`) is a **public-ready, Apache-2.0 Open-Core** multilingual commerce intelligence, anti-slop verification, feed linter, bounded self-improving memory, and UCP-over-MCP toolkit.

**Treat every commit from Day 1 as public.** Never commit secrets, proprietary business code, private database schemas, or internal credentials.

## 1. Authoritative Specifications

1. Master Technical Specification: `docs/TRD.md`
2. Live Progress & Verification Gate Tracker: `EXECUTION_CHECKLIST.md`
3. Workspace Rules: `.agents/rules/core-invariants.md` and `.agents/rules/no-overengineering.md`

Execute strictly **phase by phase (`Phase 0` → `Phase 5`)**. Never skip a phase or mark a checklist item `[x]` until its exact verification commands pass with exit code `0`.

## 2. Non-Negotiable Engineering Invariants

1. **Open-Core Isolation:** All marketplace, geo-SLA, LLM, and external source integrations MUST sit behind `typing.Protocol` interfaces in `src/bazaar_radar/ports/` and be extensible via Python entry points (`[project.entry-points."bazaar_radar.plugins"]`). Zero proprietary coupling in core.
2. **Deterministic First, LLM Last:** Currency parsing (`IRR`/`IRT`/`USD`/`EUR`), Bayesian seller trust updates, 64-bit SimHash / MinHash anti-slop, IQR price-scale outlier detection, live destination price diffing, counterfactual regret math, and `Ed25519` signing MUST be 100% deterministic Python. Never delegate numeric, financial, or cryptographic logic to an LLM.
3. **Bounded Compact Storage (`<= 100 MB`):** Raw `ephemeral_events` MUST enforce a 48-hour TTL purge. Long-term memory stores only `O(1)` Bayesian parameters per `seller_key`, capped LRU `slop_fingerprints` (`<= 500,000` rows / `~20 MB`), and compact versioned JSON/YAML locale/rule packs.
4. **Honest Evidence & Freshness (`W3C PROV-O`):** Every claim carries `status` (`verified_by_manufacturer`, `seller_claimed`, `geo_verified`, `conflicting`, `unknown`), `source_uri`, `observed_at`, and `expires_at`. Never fabricate prices, links, or specs.
5. **Fail-Closed Security & SSRF Protection:** Validate every outbound URL (including every HTTP redirect hop) via `SSRFGuard` blocking loopback, link-local, RFC1918, and IPv6 ULA ranges. Respect `robots.txt` and per-domain rate limits. Never bypass CAPTCHAs or auth gates.
6. **Zero-Retention Media:** Never persist uploaded images/screenshots to disk beyond request memory.
7. **MIOU-Safe MCP Server:** Never read browser cookies, local profiles, or execute hidden code. Every MCP tool MUST declare explicit `readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`, input schema, and `outputSchema`.
8. **Anti-Poisoning Quorum:** `Sleep-Time Consolidator` MUST require `distinct_actors >= 5` independent hashed sessions before promoting any learned synonym/pattern, and `DSPy` optimization outputs MUST pass the 50-case Golden Calibration & Zero-Bias Regression Gate before activation.
9. **Simplicity & Anti-Over-Engineering:** Write the smallest, clearest, well-typed code that satisfies `docs/TRD.md`. No speculative factories, abstract base-class hierarchies, or dead code.
10. **Mandatory Quality Gates:** Before closing any phase, run and pass:
    - `uv run ruff check .`
    - `uv run mypy --strict src tests`
    - `uv run pytest -q`
    - `uv run bandit -r src -q`

## 3. Recommended Skills for Coding Agents

When available in the agent environment, activate and follow:
- `ponytail` (simplest clean implementation, zero bloat)
- `async-python-patterns` (strict timeouts, semaphores, cancellation safety)
- `python-performance-optimization` (hot-path profiling, `O(n)` Aho-Corasick, generators, `lru_cache`)
- `mcp-builder` (Streamable HTTP stateless JSON, tool annotations, actionable error messages)
- `best-practices` & `system-design-primer` (security headers, statelessness, backpressure)
