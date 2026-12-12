"""Official opt-in commerce connectors and allowlist-gated external MCP bridge."""

from bazaar_radar.connectors.external_mcp_bridge import AllowedMcpServer, ExternalMcpBridge
from bazaar_radar.connectors.open_facts import (
    OpenFactsClient,
    OpenFactsDataset,
    OpenFactsProduct,
    infer_open_facts_datasets,
    is_globally_routable_gtin,
    to_evidence_claims,
)
from bazaar_radar.connectors.shopify_ucp import ShopifyUcpCatalogAdapter
from bazaar_radar.connectors.woocommerce_mcp import WooCommerceMcpCatalogAdapter

__all__ = [
    "AllowedMcpServer",
    "ExternalMcpBridge",
    "OpenFactsClient",
    "OpenFactsDataset",
    "OpenFactsProduct",
    "ShopifyUcpCatalogAdapter",
    "WooCommerceMcpCatalogAdapter",
    "infer_open_facts_datasets",
    "is_globally_routable_gtin",
    "to_evidence_claims",
]
