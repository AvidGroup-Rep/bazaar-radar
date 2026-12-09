# Bazaar Radar for WooCommerce (1-Click WordPress Plugin)

Zero-dependency, HPOS-compatible, read-only WordPress plugin (`< 20 KB`) exposing:
- `GET /.well-known/ucp`
- `POST /wp-json/bazaar-radar/v1/mcp` (`woocommerce/list-products`, `woocommerce/get-product`, `MIOU-Safe` read-only)
- `GET /wp-json/bazaar-radar/v1/catalog` (`ETag` / `304 Not Modified`)
- Built-in **AI-Readiness Health Linter** (`WooCommerce -> Bazaar Radar AI`) catching 10x currency typos and missing specs
- Opt-in `ProductGroup` JSON-LD & non-blocking `HMAC-SHA256` price/stock change webhooks

## Install in 5 Seconds
1. Download `bazaar-radar-woocommerce.zip` from [GitHub Releases](https://github.com/AvidGroup-Rep/bazaar-radar/releases).
2. In WordPress Admin: **Plugins -> Add New -> Upload Plugin -> Activate**.
3. Connect from Python with `WooCommerceMcpCatalogAdapter`:
```python
from bazaar_radar.connectors import WooCommerceMcpCatalogAdapter

woo = WooCommerceMcpCatalogAdapter(
    "https://yourstore.example",
    endpoint_path="/wp-json/bazaar-radar/v1/mcp",
    bearer_token=None,  # or your read-only X-Bazaar-Radar-Token
)
```
