"""JIT live destination truth check parsing Google 2026 JSON-LD Product/ProductGroup & Offer."""

from __future__ import annotations

import json
import re
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from bazaar_radar.evidence.fetcher import SafeFetcher
from bazaar_radar.linter.models import FeedItemInput, LintIssue
from bazaar_radar.normalizer.currency import parse_money
from bazaar_radar.normalizer.locale_loader import load_locale

_JSONLD_RE = re.compile(
    r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.IGNORECASE | re.DOTALL,
)


def _node_types(node: dict[str, Any]) -> set[str]:
    raw = node.get("@type", "")
    if isinstance(raw, list):
        return {str(t).strip().lower() for t in raw}
    return {str(raw).strip().lower()}


def _walk_offers(node: Any) -> list[dict[str, Any]]:
    offers: list[dict[str, Any]] = []
    if isinstance(node, list):
        for item in node:
            offers.extend(_walk_offers(item))
        return offers
    if not isinstance(node, dict):
        return offers

    types = _node_types(node)
    if "offer" in types or "aggregateoffer" in types:
        offers.append(node)
    if ("product" in types or "productgroup" in types) and "offers" in node:
        raw_offers = node["offers"]
        if isinstance(raw_offers, dict):
            offers.append(raw_offers)
        elif isinstance(raw_offers, list):
            offers.extend(o for o in raw_offers if isinstance(o, dict))
    if "productgroup" in types and "hasVariant" in node:
        offers.extend(_walk_offers(node["hasVariant"]))
    if "@graph" in node:
        offers.extend(_walk_offers(node["@graph"]))
    return offers


def _walk_products(node: Any) -> list[dict[str, Any]]:
    products: list[dict[str, Any]] = []
    if isinstance(node, list):
        for item in node:
            products.extend(_walk_products(item))
        return products
    if not isinstance(node, dict):
        return products
    types = _node_types(node)
    if "product" in types or "productgroup" in types:
        products.append(node)
    if "hasVariant" in node:
        products.extend(_walk_products(node["hasVariant"]))
    if "@graph" in node:
        products.extend(_walk_products(node["@graph"]))
    return products


def extract_jsonld_offers(html: str) -> list[dict[str, Any]]:
    """Extract schema.org Offer dicts from JSON-LD (Product, ProductGroup, @graph)."""
    offers: list[dict[str, Any]] = []
    for match in _JSONLD_RE.finditer(html):
        raw = match.group(1).strip()
        if not raw:
            continue
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            continue
        offers.extend(_walk_offers(parsed))
    return offers


def extract_jsonld_products(html: str) -> list[dict[str, Any]]:
    """Extract schema.org Product/ProductGroup dicts from JSON-LD script blocks."""
    products: list[dict[str, Any]] = []
    for match in _JSONLD_RE.finditer(html):
        raw = match.group(1).strip()
        if not raw:
            continue
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            continue
        products.extend(_walk_products(parsed))
    return products


def extract_product_categories(product: dict[str, Any]) -> list[str]:
    """Extract Google July 2026 `Product.category` labels and `CategoryCode` values."""
    raw = product.get("category")
    if raw is None:
        return []
    entries = raw if isinstance(raw, list) else [raw]
    out: list[str] = []
    for entry in entries:
        if isinstance(entry, str) and entry.strip():
            out.append(entry.strip())
        elif isinstance(entry, dict):
            code_val = str(entry.get("codeValue") or entry.get("name") or "").strip()
            if code_val:
                out.append(code_val)
    return out


def _parse_iso_date(raw: Any) -> date | None:
    if not isinstance(raw, str) or not raw.strip():
        return None
    text = raw.strip().replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(text).date()
    except ValueError:
        try:
            return date.fromisoformat(text[:10])
        except ValueError:
            return None


async def check_destination_truth(
    item: FeedItemInput,
    *,
    fetcher: SafeFetcher,
    locale: str = "en",
    price_tolerance_ratio: float = 0.01,
    locales_dir: Path | None = None,
    now: datetime | None = None,
    check_policies: bool = False,
) -> list[LintIssue]:
    """Fetch live item URL via SafeFetcher and check price, stock & Google 2026 JSON-LD rules."""
    if not item.url:
        return []

    pack = load_locale(locale, locales_dir)
    msgs = pack.messages
    check_today = (now or datetime.now(UTC)).date()
    doc = await fetcher.fetch(item.url)
    offers = extract_jsonld_offers(doc.raw_html)
    if not offers:
        return []

    live_offer = offers[0]
    issues: list[LintIssue] = []

    # Price drift check
    live_price_raw = live_offer.get("price")
    feed_price: float | None = None
    if isinstance(item.price, (int, float)):
        feed_price = float(item.price)
    else:
        parsed_feed = parse_money(
            item.price, locale=pack.locale, convert_rial_to_toman=False, locales_dir=locales_dir
        )
        if parsed_feed is not None:
            feed_price = float(parsed_feed.amount_minor)

    if live_price_raw is not None and feed_price is not None and feed_price > 0:
        try:
            live_price = float(str(live_price_raw).replace(",", ""))
        except ValueError:
            live_price = None
        if live_price is not None:
            drift = abs(live_price - feed_price) / feed_price
            if drift > price_tolerance_ratio:
                issues.append(
                    LintIssue(
                        item_id=item.item_id,
                        code="DESTINATION_PRICE_DRIFT",
                        severity="error",
                        message=msgs["issue_destination_price_drift"].format(
                            live_price=live_price, feed_price=feed_price
                        ),
                        field="price",
                    )
                )

    # Stock mismatch check
    availability = str(live_offer.get("availability", "")).lower()
    if item.in_stock and "outofstock" in availability:
        issues.append(
            LintIssue(
                item_id=item.item_id,
                code="OUT_OF_STOCK_MISMATCH",
                severity="error",
                message=msgs["issue_out_of_stock_mismatch"],
                field="in_stock",
            )
        )

    # Google 2026 strict Offer.priceValidUntil expiry guard (past dates risk listing drop)
    valid_until = _parse_iso_date(live_offer.get("priceValidUntil"))
    if valid_until is not None and valid_until < check_today:
        issues.append(
            LintIssue(
                item_id=item.item_id,
                code="EXPIRED_PRICE_VALID_UNTIL",
                severity="warning",
                message=(
                    f"JSON-LD Offer.priceValidUntil ({valid_until.isoformat()}) is in the past; "
                    "Google Merchant listings may drop expired sale offers."
                ),
                field="priceValidUntil",
            )
        )

    if check_policies:
        if (
            "hasMerchantReturnPolicy" not in doc.raw_html
            and "MerchantReturnPolicy" not in doc.raw_html
        ):
            issues.append(
                LintIssue(
                    item_id=item.item_id,
                    code="MISSING_RETURN_POLICY_SCHEMA",
                    severity="warning",
                    message=(
                        "Page JSON-LD lacks hasMerchantReturnPolicy "
                        "(recommended for Google 2026 Merchant Listings & AI Mode)."
                    ),
                    field="hasMerchantReturnPolicy",
                )
            )
        if (
            "shippingDetails" not in doc.raw_html
            and "OfferShippingDetails" not in doc.raw_html
        ):
            issues.append(
                LintIssue(
                    item_id=item.item_id,
                    code="MISSING_SHIPPING_DETAILS_SCHEMA",
                    severity="warning",
                    message=(
                        "Page JSON-LD lacks shippingDetails "
                        "(recommended for Google 2026 Merchant Listings & AI Mode)."
                    ),
                    field="shippingDetails",
                )
            )
        feed_gtin = item.attributes.get("gtin")
        if (
            isinstance(feed_gtin, str)
            and feed_gtin.strip()
            and feed_gtin.strip() not in doc.raw_html
        ):
            issues.append(
                LintIssue(
                    item_id=item.item_id,
                    code="DESTINATION_GTIN_PARITY_MISMATCH",
                    severity="warning",
                    message=(
                        f"Feed GTIN '{feed_gtin.strip()}' not found in live "
                        "destination HTML/JSON-LD."
                    ),
                    field="gtin",
                )
            )
        feed_brand = item.attributes.get("brand")
        if (
            isinstance(feed_brand, str)
            and feed_brand.strip()
            and feed_brand.strip().lower() not in doc.raw_html.lower()
        ):
            issues.append(
                LintIssue(
                    item_id=item.item_id,
                    code="DESTINATION_BRAND_PARITY_MISMATCH",
                    severity="warning",
                    message=(
                        f"Feed brand '{feed_brand.strip()}' not found in live "
                        "destination HTML/JSON-LD."
                    ),
                    field="brand",
                )
            )
        highlights = item.attributes.get("product_highlight")
        if isinstance(highlights, list):
            valid_hl = [
                str(h).strip() for h in highlights if 3 <= len(str(h).strip()) <= 150
            ]
            if len(valid_hl) < 2 or len(valid_hl) > 10:
                issues.append(
                    LintIssue(
                        item_id=item.item_id,
                        code="INVALID_PRODUCT_HIGHLIGHTS",
                        severity="warning",
                        message=(
                            "Google AI Mode recommends 2-10 concise product_highlight "
                            "bullets (<= 150 chars each)."
                        ),
                        field="product_highlight",
                    )
                )

    return issues
