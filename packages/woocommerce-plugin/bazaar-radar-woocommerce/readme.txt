=== Bazaar Radar — Agentic Commerce & AI-Readiness for WooCommerce ===
Contributors: bazaar-radar
Tags: woocommerce, mcp, ucp, acp, llms-txt, geo, seo, json-ld, schema
Requires at least: 6.0
Tested up to: 6.8
Requires PHP: 7.4
Stable tag: 0.7.0
License: Apache-2.0
License URI: https://www.apache.org/licenses/LICENSE-2.0

One-click read-only UCP-over-MCP bridge, cached OpenAI ACP feed & /llms.txt, robots.txt AI crawler governance, GEO/SEO & 10x/100x health linter, Google 2026 JSON-LD, and HMAC webhooks for WooCommerce.

== Description ==

Make your WooCommerce store readable by Google Gemini (UCP), ChatGPT Shopping (ACP), Perplexity, Claude, Cursor, Codex, and Antigravity with zero Composer dependencies, HPOS compatibility, and zero slowdown on customer page loads:

* **Read-Only UCP + MCP (`MIOU-Safe-v1`):** Exposes `/.well-known/ucp`, `POST /wp-json/bazaar-radar/v1/mcp` (`woocommerce/list-products`, `woocommerce/get-product`, `woocommerce/store-info`), and `GET /wp-json/bazaar-radar/v1/catalog` with `ETag` / `304 Not Modified`. Never accesses orders, customers, or payment data.
* **Cached OpenAI/Stripe ACP 2026 Feed (`/acp-feed`):** Paginated (`per_page <= 50`) feed backed by a 5-minute WordPress Transient cache + `ETag/304` (0 DB queries on repeated polls), including `brand`, `gtin`/`mpn`, `image_url`, `unit_pricing_measure`, and `listing_has_variations`.
* **Cached `/llms.txt` (6-Hour Transient + `ETag/304`):** Serves a clean Markdown index of your store, UCP/ACP endpoints, top categories, and shipping/return policy links with 1-click cache flush in Admin.
* **Opt-In `robots.txt` AI Crawler Governance:** Explicitly allows AI shopping search bots (`OAI-SearchBot`, `PerplexityBot`, `Googlebot`) while optionally blocking training-only scrapers (`GPTBot`, `CCBot`, `ClaudeBot`, `Google-Extended`).
* **1-Click Store Health & SEO/GEO Audit:** Inside `WooCommerce -> Bazaar Radar AI`, scores average GEO readiness (0–100) and flags 10x/100x currency typos, zero prices, missing attributes/brand/GTIN, invalid or in-store scale GS1 GTINs (`02/04/20-29`), ACP titles > 150 chars, title cannibalization pairs, OOS equity, and unit-price readiness — with direct product edit links.
* **Google 2026 JSON-LD (`Product` & `ProductGroup`):** Emits clean schema.org markup with `brand`, GS1-validated `gtin`, `additionalProperty` (`PropertyValue` technical attributes & weight), `CategoryCode`, and dynamic `priceValidUntil`.
* **Opt-In Real-Time Price/Stock Webhooks:** Non-blocking `HMAC-SHA256` signed pings on price or stock updates.

== Installation ==

1. Upload `bazaar-radar-woocommerce.zip` via **Plugins -> Add New -> Upload Plugin**.
2. Activate the plugin.
3. Open **WooCommerce -> Bazaar Radar AI** to run your 1-click Health & GEO check, configure `/llms.txt` or `robots.txt` governance, or copy your MCP/ACP endpoint URLs.

== Changelog ==

= 0.7.0 =
* Emits WooCommerce technical attributes and weight as Schema.org `additionalProperty` (`PropertyValue`) in `Product` and `ProductGroup` JSON-LD with zero extra database queries.
* Added pure-PHP GS1 Modulo-10 check-digit validation + dummy (`0000...`) and in-store scale prefix (`02/04/20-29`) filtering in Admin Health Check and public JSON-LD output.

= 0.6.0 =
* Fixed `/acp-feed` field mapping (`item_id`, `title`, `url`, `category`, `image_url`, `brand`, `gtin`, `listing_has_variations`).
* Added opt-in `robots.txt` AI crawler governance filter and Admin status indicator.
* Upgraded `/llms.txt` with custom summary, policy links, auto-invalidation, and 1-click cache flush.
* Expanded 1-click Admin Health Check with GEO Readiness Score (0–100), title cannibalization detector, OOS equity count, missing brand, unit-price readiness, and clickable edit links.
* Added `woocommerce/store-info` read-only MCP tool and full JSON `inputSchema` on all MCP tools.
* Extended Google 2026 JSON-LD with `brand`, `gtin`, and simple `Product` support.
