# UCP-over-MCP Guide (`en`)

## 1. Discovery Manifest (`GET /.well-known/ucp`)

Start the server (`uv run bazaar-radar serve --host 127.0.0.1 --port 8088`) and query `GET /.well-known/ucp`. It returns a schema-validated [`UcpManifest`](../../schemas/ucp_manifest.schema.json) advertising:
- `ucp_version: "2026-01"`
- `supported_locales: ["en", "fa"]`
- `mcp_streamable_http`: `/mcp/` (`stateless_json: true`, `security_profile: "MIOU-Safe-v1"`)
- All 7 annotated capabilities and MIOU-Safe security invariants.

## 2. Transports

- **Python `stdio` (Antigravity / Claude Desktop):**
  ```bash
  uv run bazaar-radar mcp --transport stdio
  ```
- **Streamable HTTP Stateless JSON (Cursor / Web Agents):**
  ```bash
  uv run bazaar-radar serve --host 127.0.0.1 --port 8088
  # Endpoint: POST http://127.0.0.1:8088/mcp/
  ```
- **TypeScript Bridge (`@modelcontextprotocol/server` v2):**
  ```bash
  cd packages/mcp-ts-bridge && npm install && npm run build
  BAZAAR_RADAR_MCP_URL=http://127.0.0.1:8088/mcp/ npm start
  ```

## 3. All 7 MIOU-Safe Tools

1. `bazaar_normalize_query` — Unicode/BiDi normalization, `O(n)` Aho-Corasick synonyms, deterministic `IRT`/`IRR`/`USD`/`EUR` money parsing.
2. `bazaar_research_market` — 30-day multi-source research (RSS, Web, YouTube transcripts, discovered plugins) + SimHash/MinHashLSH anti-slop + high-severity alert lane.
3. `bazaar_lint_feed` — Deterministic 10x median outlier check, category specs, vague claims, and freshness TTL.
4. `bazaar_verify_offer_evidence` — Reconciles W3C PROV-O claims and returns a cryptographically verified `SignedDecisionReceipt` (`Ed25519` signature + `public_key_b64`).
5. `bazaar_assess_regret` — Counterfactual buy-now vs wait-for-drop verdict.
6. `bazaar_catalog_search` — Open-core `ICatalogProvider` plugin search (auto-discovered via `bazaar_radar.plugins`).
7. `bazaar_create_checkout_link` — Idempotent checkout URL generation via `ICatalogProvider`.
