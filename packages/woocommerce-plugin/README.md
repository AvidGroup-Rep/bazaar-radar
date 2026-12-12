# Bazaar Radar for WooCommerce (`v0.7.0` — 1-Click WordPress Plugin)

Zero-dependency, HPOS-compatible, read-only WordPress plugin that makes any WooCommerce store readable by **Google Gemini (`UCP`)**, **ChatGPT Shopping (`ACP`)**, **Perplexity**, **Claude**, **Cursor**, **Codex**, and **Antigravity** — with zero impact on customer page loads.

## What It Exposes (Read-Only, `MIOU-Safe-v1`)
- **`GET /.well-known/ucp`** — Google UCP 2026-01 discovery manifest (links to MCP, Catalog REST, ACP feed, and `/llms.txt`).
- **`POST /wp-json/bazaar-radar/v1/mcp`** — Stateless JSON-RPC 2.0 MCP server with 3 strictly annotated read-only tools (`woocommerce/list-products`, `woocommerce/get-product`, `woocommerce/store-info`). Never accesses orders, customers, or payment data.
- **`GET /wp-json/bazaar-radar/v1/acp-feed`** — OpenAI/Stripe ACP 2026 paginated feed backed by a **5-minute Transient cache + `ETag/304`** (0 DB queries on repeated polls), including `brand`, `gtin`/`mpn`, `image_url`, `unit_pricing_measure`, and `listing_has_variations`.
- **`GET /wp-json/bazaar-radar/v1/catalog`** — Paginated catalog JSON with `ETag/304`.
- **`GET /llms.txt`** — **6-hour Transient-cached + `ETag/304`** Markdown index of your store, UCP/ACP endpoints, top categories, and shipping/returns policy URLs.
- **Opt-In `robots.txt` AI Crawler Governance** — Explicitly allows AI shopping search bots (`OAI-SearchBot`, `PerplexityBot`, `Googlebot`) while optionally blocking training-only scrapers (`GPTBot`, `CCBot`, `ClaudeBot`, `Google-Extended`).
- **1-Click Store Health & SEO/GEO Audit (`WooCommerce -> Bazaar Radar AI`)** — Scores store GEO readiness (`0–100`) and catches 10x/100x price typos, zero prices, missing attributes/brand/GTIN, invalid or internal store-scale GS1 GTINs (`02/04/20-29`), ACP titles > 150 chars, title cannibalization pairs, OOS equity, and unit-price readiness, with clickable edit links (RTL Persian & LTR English).
- **Google 2026 JSON-LD (`Product` & `ProductGroup`)** — Emits `brand`, GS1-validated `gtin`, `additionalProperty` (`PropertyValue` product attributes & weight), `CategoryCode`, and dynamic `priceValidUntil`.
- **Opt-In Real-Time Webhooks** — Non-blocking `HMAC-SHA256` signed HTTPS pings on price or stock updates.

## Install in 5 Seconds
1. Download `bazaar-radar-woocommerce.zip` from this folder or [GitHub Releases](https://github.com/AvidGroup-Rep/bazaar-radar/releases).
2. In WordPress Admin: **Plugins -> Add New -> Upload Plugin -> Activate**.
3. Open **WooCommerce -> Bazaar Radar AI** to run your health check or copy your endpoint URLs.

## Connect From Python (`WooCommerceMcpCatalogAdapter`)
```python
from bazaar_radar.connectors import WooCommerceMcpCatalogAdapter

woo = WooCommerceMcpCatalogAdapter(
    "https://yourstore.example",
    endpoint_path="/wp-json/bazaar-radar/v1/mcp",
    bearer_token=None,  # or your read-only X-Bazaar-Radar-Token
)
```
