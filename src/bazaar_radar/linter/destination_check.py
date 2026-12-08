"""JIT live destination truth check parsing JSON-LD schema.org/Product & Offer."""

from __future__ import annotations

import json
import re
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


def _walk_offers(node: Any) -> list[dict[str, Any]]:
    offers: list[dict[str, Any]] = []
    if isinstance(node, list):
        for item in node:
            offers.extend(_walk_offers(item))
        return offers
    if not isinstance(node, dict):
        return offers

    node_type = str(node.get("@type", "")).lower()
    if node_type == "offer":
        offers.append(node)
    elif node_type == "product" and "offers" in node:
        raw_offers = node["offers"]
        if isinstance(raw_offers, dict):
            offers.append(raw_offers)
        elif isinstance(raw_offers, list):
            offers.extend(o for o in raw_offers if isinstance(o, dict))

    if "@graph" in node:
        offers.extend(_walk_offers(node["@graph"]))
    return offers


def extract_jsonld_offers(html: str) -> list[dict[str, Any]]:
    """Extract schema.org Offer dicts from JSON-LD script blocks in an HTML page."""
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


async def check_destination_truth(
    item: FeedItemInput,
    *,
    fetcher: SafeFetcher,
    locale: str = "en",
    price_tolerance_ratio: float = 0.01,
    locales_dir: Path | None = None,
) -> list[LintIssue]:
    """Fetch live item URL via SafeFetcher and compare JSON-LD Offer price & stock against feed."""
    if not item.url:
        return []

    pack = load_locale(locale, locales_dir)
    msgs = pack.messages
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

    return issues
