=== Bazaar Radar — Agentic Commerce & AI-Readiness for WooCommerce ===
Contributors: bazaar-radar
Tags: woocommerce, mcp, ucp, ai-shopping, json-ld, schema
Requires at least: 6.0
Tested up to: 6.8
Requires PHP: 7.4
Stable tag: 0.3.1
License: Apache-2.0
License URI: https://www.apache.org/licenses/LICENSE-2.0

One-click read-only UCP-over-MCP bridge, ETag/304 catalog feed, 10x currency & spec AI health linter, ProductGroup JSON-LD, and opt-in HMAC webhooks for WooCommerce.

== Description ==

Make your WooCommerce store instantly readable by AI shopping assistants (Antigravity, Claude, Cursor, Codex, and Bazaar Radar) with zero Composer dependencies and zero impact on shared hosting:

* **Read-Only UCP + MCP (`MIOU-Safe-v1`):** Exposes `/.well-known/ucp`, `POST /wp-json/bazaar-radar/v1/mcp`, and `GET /wp-json/bazaar-radar/v1/catalog` with `ETag` / `304 Not Modified`. Never accesses orders, customers, or payment data.
* **Built-in Store AI-Readiness Health Check:** Flags 10x currency-scale mistakes (e.g. Rial/Toman), zero prices, and missing technical attributes right inside `WooCommerce -> Bazaar Radar AI`.
* **JSON-LD `ProductGroup`:** Emits clean schema.org `ProductGroup` + `Offer` markup for variable products.
* **Opt-In Real-Time Price/Stock Webhooks:** Non-blocking `HMAC-SHA256` signed pings on price or stock changes for zero-crawl freshness.

== Installation ==

1. Upload `bazaar-radar-woocommerce.zip` via **Plugins -> Add New -> Upload Plugin**.
2. Activate the plugin.
3. Open **WooCommerce -> Bazaar Radar AI** to run your 1-click health check or copy your MCP endpoint URL.
