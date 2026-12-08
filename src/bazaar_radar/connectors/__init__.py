"""Official opt-in commerce connectors and allowlist-gated external MCP bridge."""

from bazaar_radar.connectors.external_mcp_bridge import AllowedMcpServer, ExternalMcpBridge
from bazaar_radar.connectors.shopify_ucp import ShopifyUcpCatalogAdapter
from bazaar_radar.connectors.woocommerce_mcp import WooCommerceMcpCatalogAdapter

__all__ = [
    "AllowedMcpServer",
    "ExternalMcpBridge",
    "ShopifyUcpCatalogAdapter",
    "WooCommerceMcpCatalogAdapter",
]
