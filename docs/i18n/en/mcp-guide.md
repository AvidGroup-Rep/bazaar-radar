# MCP, UCP & AP2 Integration Guide (`v0.7.0`)

Bazaar Radar exposes **9 MIOU-Safe annotated MCP tools** over `stdio` or Stateless Streamable HTTP (`POST /mcp/`), plus `GET /.well-known/ucp` for automatic discovery. Zero external LLM API keys are needed.

## Quick Setup (Direct from PyPI)

### Antigravity / Claude Desktop (`mcp_config.json`)
```json
{
  "mcpServers": {
    "bazaar-radar": {
      "command": "uvx",
      "args": ["bazaar-radar", "mcp", "--transport", "stdio"]
    }
  }
}
```

### OpenAI Codex (`~/.codex/config.toml`)
```toml
[mcp_servers.bazaar-radar]
command = "uvx"
args = ["bazaar-radar", "mcp", "--transport", "stdio"]
```

### Streamable HTTP (`POST /mcp/` + `GET /.well-known/ucp`)
```bash
uvx bazaar-radar serve --host 127.0.0.1 --port 8088
curl -s http://127.0.0.1:8088/.well-known/ucp
```

## All 9 MCP Tools

| Tool | `readOnlyHint` | `openWorldHint` | Key Inputs & Output |
| :--- | :---: | :---: | :--- |
| `bazaar_normalize_query` | `true` | `false` | `query`, `locale` → normalized text, synonyms, exact `Decimal` money |
| `bazaar_research_market` | `true` | `true` | `query`, `rss_urls`, `web_urls`, `enable_web_search`, `locale`, `window_days` → deduplicated 30d findings (`SearXNG`/`ddgs` + `BM25`-pruned Markdown) + `Alert Lane` |
| `bazaar_lint_feed` | `true` | `true` | `items`, `locale`, `max_price_age_hours`, **`spec` (`ucp\|acp\|both`)** → `LintReport` |
| `bazaar_verify_offer_evidence` | `true` | `true` | `claims`, `seller_key`, `variant_id`, `price_text` → `Ed25519` `SignedDecisionReceipt` |
| `bazaar_assess_regret` | `true` | `false` | `current_price_minor`, `price_history` → 30-day buy-now vs. wait verdict |
| `bazaar_check_compatibility` | `true` | `false` | `texts`, `locale`, `user_constraints` → electronics & skincare conflict/missing-accessory findings |
| `bazaar_audit_seo_geo` | `true` | `false` | `robots_txt`, `urls`, `page_html`, `llms_txt`, `catalog_pages` → AI crawler governance, facet bloat, cannibalization, OOS equity, GEO score (0–100) |
| `bazaar_catalog_search` | `true` | `false` | `query`, `locale`, `limit` → live offers from registered `ICatalogProvider` plugins |
| `bazaar_create_checkout_link` | `false` | `false` | `seller_key`, `variant_id`, `qty`, **`include_ap2_mandate_draft`**, `max_price_minor`, `currency` → checkout URL + optional `Ed25519`-signed **`PurchaseMandateDraft`** (`AP2-Mandate-Draft-v1`, zero fund movement) |

## Verifying `Ed25519` Receipts & AP2 Mandate Drafts
Both `SignedDecisionReceipt` and `PurchaseMandateDraft` are canonicalized via `RFC 8785` (`canonical_json_bytes`) and signed with `Ed25519`. Downstream orchestrators verify them fail-closed using `verify_decision_receipt()` and `verify_purchase_mandate_draft()` (which checks signature, `expires_at`, and `sku_sha256`).

## WooCommerce Storefront MCP Bridge (`v0.6.0`)
Stores using the 1-click plugin (`packages/woocommerce-plugin/bazaar-radar-woocommerce.zip`) expose a read-only JSON-RPC 2.0 MCP endpoint at `POST /wp-json/bazaar-radar/v1/mcp` with 3 annotated tools (`woocommerce/list-products`, `woocommerce/get-product`, `woocommerce/store-info`) plus `GET /.well-known/ucp`, `GET /wp-json/bazaar-radar/v1/acp-feed`, and `GET /llms.txt`. Connect it via `WooCommerceMcpCatalogAdapter`.
