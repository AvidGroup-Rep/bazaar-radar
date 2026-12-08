# Bazaar Radar Architecture (`en`)

Bazaar Radar follows a **Hexagonal (Ports & Adapters)** open-core design:

1. **Ports (`src/bazaar_radar/ports/`):** Five `typing.Protocol` interfaces (`ISourceProvider`, `ICatalogProvider`, `IGeoSlaProvider`, `ILlmRouter`, `ICompactMemoryStore`) decouple core deterministic logic from external marketplaces or private adapters.
2. **Deterministic Core:**
   - `normalizer/`: Unicode/BiDi normalization, `O(n)` Aho-Corasick synonym expansion, exact `Decimal` currency parsing (`IRT`/`IRR`/`USD`/`EUR`).
   - `evidence/`: Fail-closed `SSRFGuard`, `SafeFetcher` (`robots.txt` + `trafilatura`), 64-bit `SimHash` + `MinHashLSH` anti-slop, `NetworkX` review-ring detection, `W3C PROV-O` `Ed25519` receipts.
   - `linter/`: 10x median outlier check, category spec completeness, vague-claim detection, freshness TTL, and JIT `JSON-LD` destination truth verification.
   - `memory/`: SQLite WAL bounded store (`<= 100 MB` invariant: 48h ephemeral purge, `O(1)` Beta-Binomial trust with `H=45d`, 500k LRU SimHash cap, `Quorum >= 5` synonym promotion).
   - `regret/`: Deterministic 30-day counterfactual regret scoring and 48h post-purchase `ShadowGuard`.
3. **Interfaces:** Typer CLI (`bazaar-radar`), FastAPI Web API & BiDi `/linter` UI, and `UCP-over-MCP` (`/.well-known/ucp` + `/mcp` Streamable HTTP + `stdio`).
