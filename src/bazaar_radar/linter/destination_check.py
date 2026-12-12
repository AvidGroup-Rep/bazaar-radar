"""JIT live destination truth check across JSON-LD, Microdata, OpenGraph & zero-LLM spec parity."""

from __future__ import annotations

import json
import re
from datetime import UTC, date, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

import lxml.html
from pydantic import BaseModel, ConfigDict, Field

from bazaar_radar.errors import BazaarRadarError
from bazaar_radar.evidence.fetcher import SafeFetcher
from bazaar_radar.linter.models import FeedItemInput, LintIssue
from bazaar_radar.normalizer.currency import parse_money
from bazaar_radar.normalizer.engine import expand_synonyms, normalize_text
from bazaar_radar.normalizer.locale_loader import load_locale, resolve_category_spec

if TYPE_CHECKING:
    from bazaar_radar.connectors.open_facts import OpenFactsClient

_JSONLD_RE = re.compile(
    r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.IGNORECASE | re.DOTALL,
)
_FIRST_FLOAT_RE = re.compile(r"[-+]?\d+(?:\.\d+)?")
_GTIN_KEYS: tuple[str, ...] = ("gtin", "gtin13", "gtin12", "gtin14", "gtin8", "ean", "upc")
_SCALAR_SPEC_KEYS: tuple[str, ...] = (
    "weight",
    "color",
    "material",
    "size",
    "countryOfOrigin",
    "width",
    "height",
    "depth",
)


class StructuredPageData(BaseModel):
    """Unified zero-LLM product & offer metadata from JSON-LD, Microdata, and OpenGraph."""

    model_config = ConfigDict(strict=True, frozen=True)

    offers: list[dict[str, Any]] = Field(default_factory=list)
    products: list[dict[str, Any]] = Field(default_factory=list)
    brands: list[str] = Field(default_factory=list)
    gtins: list[str] = Field(default_factory=list)
    mpns: list[str] = Field(default_factory=list)
    additional_properties: dict[str, str] = Field(default_factory=dict)


def _node_types(node: dict[str, Any]) -> set[str]:
    raw = node.get("@type", "")
    if isinstance(raw, list):
        return {str(t).strip().lower().rsplit("/", 1)[-1] for t in raw}
    return {str(raw).strip().lower().rsplit("/", 1)[-1]}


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


def _parse_jsonld_blocks(html: str) -> list[Any]:
    blocks: list[Any] = []
    if "ld+json" not in html.lower():
        return blocks
    for match in _JSONLD_RE.finditer(html):
        raw = match.group(1).strip()
        if not raw:
            continue
        try:
            blocks.append(json.loads(raw))
        except json.JSONDecodeError:
            continue
    return blocks


def extract_jsonld_offers(html: str) -> list[dict[str, Any]]:
    """Extract schema.org Offer dicts from JSON-LD (Product, ProductGroup, @graph)."""
    offers: list[dict[str, Any]] = []
    for parsed in _parse_jsonld_blocks(html):
        offers.extend(_walk_offers(parsed))
    return offers


def extract_jsonld_products(html: str) -> list[dict[str, Any]]:
    """Extract schema.org Product/ProductGroup dicts from JSON-LD script blocks."""
    products: list[dict[str, Any]] = []
    for parsed in _parse_jsonld_blocks(html):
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


def _elem_microdata_value(elem: Any) -> str:
    content = elem.get("content")
    if isinstance(content, str) and content.strip():
        return content.strip()
    tag = str(getattr(elem, "tag", "")).lower()
    if tag in {"link", "a"}:
        href = elem.get("href")
        if isinstance(href, str) and href.strip():
            return href.strip()
    text_val = str(elem.text_content() or "").strip()
    return " ".join(text_val.split())


def _extract_brand_str(raw: Any) -> str | None:
    if isinstance(raw, str) and raw.strip():
        return raw.strip()
    if isinstance(raw, dict):
        name = raw.get("name")
        if isinstance(name, str) and name.strip():
            return name.strip()
    return None


def _scalar_to_str(raw: Any) -> str | None:
    if isinstance(raw, (str, int, float)) and not isinstance(raw, bool):
        val = str(raw).strip()
        return val or None
    if isinstance(raw, dict):
        nested_val = raw.get("value")
        unit = raw.get("unitText") or raw.get("unitCode") or ""
        if nested_val is not None:
            return f"{nested_val} {unit}".strip()
        name = raw.get("name")
        if isinstance(name, str) and name.strip():
            return name.strip()
    return None


def extract_structured_page_data(html: str) -> StructuredPageData:
    """Extract unified Product/Offer/Spec metadata from JSON-LD, HTML Microdata, and OpenGraph."""
    jsonld_blocks = _parse_jsonld_blocks(html)
    offers: list[dict[str, Any]] = []
    products: list[dict[str, Any]] = []
    for block in jsonld_blocks:
        offers.extend(_walk_offers(block))
        products.extend(_walk_products(block))
    brands: list[str] = []
    gtins: list[str] = []
    mpns: list[str] = []
    props: dict[str, str] = {}

    for prod in products:
        b_name = _extract_brand_str(prod.get("brand"))
        if b_name and b_name not in brands:
            brands.append(b_name)
        for gk in _GTIN_KEYS:
            gv = prod.get(gk)
            if isinstance(gv, (str, int)) and str(gv).strip():
                gs = str(gv).strip()
                if gs not in gtins:
                    gtins.append(gs)
        mpn_val = prod.get("mpn")
        if isinstance(mpn_val, (str, int)) and str(mpn_val).strip():
            ms = str(mpn_val).strip()
            if ms not in mpns:
                mpns.append(ms)
        for sk in _SCALAR_SPEC_KEYS:
            sv = _scalar_to_str(prod.get(sk))
            if sv:
                props.setdefault(normalize_text(sk), sv)

        add_props = prod.get("additionalProperty")
        if isinstance(add_props, list):
            prop_items = add_props
        elif add_props:
            prop_items = [add_props]
        else:
            prop_items = []
        for entry in prop_items:
            if not isinstance(entry, dict):
                continue
            p_name = str(entry.get("name") or entry.get("propertyID") or "").strip()
            p_val = entry.get("value")
            p_unit = str(entry.get("unitText") or entry.get("unitCode") or "").strip()
            if p_name and p_val is not None:
                combined = f"{p_val} {p_unit}".strip()
                props[normalize_text(p_name)] = combined

    html_low = html.lower()
    has_microdata = "itemprop" in html_low
    has_og = "product:" in html_low or "og:" in html_low
    if "<" in html and (has_microdata or has_og):
        try:
            doc = lxml.html.fromstring(html)
        except (ValueError, lxml.etree.ParserError):
            doc = None

        if doc is not None:
            # 1. HTML Microdata (itemscope / itemprop)
            if has_microdata:
                md_offer: dict[str, str] = {}
                if "propertyvalue" in html_low:
                    for pv_box in doc.xpath("//*[contains(@itemtype, 'PropertyValue')]"):
                        names = pv_box.xpath(".//*[@itemprop='name']")
                        vals = pv_box.xpath(".//*[@itemprop='value']")
                        units = pv_box.xpath(".//*[@itemprop='unitText']")
                        if names and vals:
                            n_str = _elem_microdata_value(names[0])
                            v_str = _elem_microdata_value(vals[0])
                            u_str = _elem_microdata_value(units[0]) if units else ""
                            if n_str and v_str:
                                props.setdefault(normalize_text(n_str), f"{v_str} {u_str}".strip())

                for elem in doc.xpath("//*[@itemprop]"):
                    raw_prop = str(elem.get("itemprop") or "").strip()
                    val = _elem_microdata_value(elem)
                    if not raw_prop or not val:
                        continue
                    for prop_token in raw_prop.split():
                        key_low = prop_token.strip().lower()
                        if key_low in {"price", "lowprice"} and "price" not in md_offer:
                            md_offer["price"] = val
                        elif key_low == "pricecurrency":
                            md_offer.setdefault("priceCurrency", val)
                        elif key_low == "availability":
                            md_offer.setdefault("availability", val)
                        elif key_low == "pricevaliduntil":
                            md_offer.setdefault("priceValidUntil", val)
                        elif key_low == "brand" and val not in brands:
                            brands.append(val)
                        elif key_low in _GTIN_KEYS and val not in gtins:
                            gtins.append(val)
                        elif key_low == "mpn" and val not in mpns:
                            mpns.append(val)

                if md_offer and ("price" in md_offer or "availability" in md_offer):
                    offers.append({"@type": "Offer", "_source": "microdata", **md_offer})

            # 2. OpenGraph & Product Meta Tags
            if has_og:
                og_offer: dict[str, str] = {}
                for meta in doc.xpath("//meta[@property or @name]"):
                    m_key = str(meta.get("property") or meta.get("name") or "").strip().lower()
                    m_val = str(meta.get("content") or "").strip()
                    if not m_key or not m_val:
                        continue
                    if m_key in {"product:price:amount", "og:price:amount"}:
                        og_offer.setdefault("price", m_val)
                    elif m_key in {"product:price:currency", "og:price:currency"}:
                        og_offer.setdefault("priceCurrency", m_val)
                    elif m_key in {"product:availability", "og:availability"}:
                        og_offer.setdefault("availability", m_val)
                    elif m_key in {"product:brand", "og:brand"} and m_val not in brands:
                        brands.append(m_val)
                    elif (
                        m_key in {"product:ean", "product:upc", "product:gtin"}
                        and m_val not in gtins
                    ):
                        gtins.append(m_val)

                if og_offer and ("price" in og_offer or "availability" in og_offer):
                    offers.append({"@type": "Offer", "_source": "opengraph", **og_offer})

    return StructuredPageData(
        offers=offers,
        products=products,
        brands=brands,
        gtins=gtins,
        mpns=mpns,
        additional_properties=props,
    )


def format_structured_header(data: StructuredPageData) -> str:
    """Render a compact `[Structured Product Data]` block for zero-token BM25 pinning."""
    lines: list[str] = []
    if data.brands:
        lines.append(f"brand: {data.brands[0]}")
    if data.gtins:
        lines.append(f"gtin: {data.gtins[0]}")
    if data.mpns:
        lines.append(f"mpn: {data.mpns[0]}")
    if data.offers:
        first = data.offers[0]
        if first.get("price") is not None:
            curr = first.get("priceCurrency", "")
            lines.append(f"price: {first['price']} {curr}".strip())
        if first.get("availability"):
            lines.append(f"availability: {first['availability']}")
    for k, v in list(data.additional_properties.items())[:15]:
        lines.append(f"{k}: {v}")
    if not lines:
        return ""
    return "[Structured Product Data]\n" + "\n".join(lines)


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


def _check_zero_llm_spec_parity(
    item: FeedItemInput,
    structured: StructuredPageData,
    *,
    locale: str,
    locales_dir: Path | None,
    msg_template: str,
) -> list[LintIssue]:
    """Compare numeric category specs in feed against page properties with 0 LLM tokens."""
    if not structured.additional_properties or not item.attributes:
        return []
    pack = load_locale(locale, locales_dir)
    resolved = resolve_category_spec(pack, item.category)
    if resolved is None:
        return []
    _archetype, cat_spec = resolved

    expanded_props: list[tuple[set[str], str, str]] = []
    for raw_k, raw_v in structured.additional_properties.items():
        exp_k, canon_k = expand_synonyms(
            normalize_text(raw_k), pack.locale, locales_dir=locales_dir
        )
        key_tokens = set(exp_k.replace("_", " ").split()) | {
            t for c in canon_k for t in c.replace("_", " ").split()
        }
        expanded_props.append((key_tokens, raw_k, raw_v))

    issues: list[LintIssue] = []
    for req in cat_spec.get("required_specs", []):
        if req.get("type") != "number":
            continue
        spec_key = str(req.get("key", ""))
        raw_feed_val = item.attributes.get(spec_key)
        if isinstance(raw_feed_val, bool) or not isinstance(raw_feed_val, (int, float)):
            continue
        feed_num = float(raw_feed_val)
        unit = normalize_text(str(req.get("unit") or ""))
        spec_tokens = {
            tok for tok in spec_key.lower().split("_") if len(tok) >= 2 and tok != unit
        }
        if not spec_tokens:
            continue

        for prop_tokens, _orig_k, prop_val in expanded_props:
            if not (spec_tokens & prop_tokens):
                continue
            norm_val = normalize_text(prop_val)
            num_match = _FIRST_FLOAT_RE.search(norm_val)
            if num_match is None:
                continue
            if unit and unit not in norm_val and len(prop_tokens & spec_tokens) == 0:
                continue
            live_num = float(num_match.group(0))
            if abs(live_num - feed_num) / max(abs(feed_num), 1.0) > 0.05:
                issues.append(
                    LintIssue(
                        item_id=item.item_id,
                        code="DESTINATION_SPEC_MISMATCH",
                        severity="warning",
                        message=msg_template.format(
                            spec_key=spec_key,
                            live_value=prop_val,
                            feed_value=raw_feed_val,
                        ),
                        field=f"attributes.{spec_key}",
                    )
                )
                break
    return issues


async def check_destination_truth(
    item: FeedItemInput,
    *,
    fetcher: SafeFetcher,
    locale: str = "en",
    price_tolerance_ratio: float = 0.01,
    locales_dir: Path | None = None,
    now: datetime | None = None,
    check_policies: bool = False,
    open_facts_client: OpenFactsClient | None = None,
) -> list[LintIssue]:
    """Fetch live item URL via SafeFetcher and check JSON-LD/Microdata/OG price, stock & specs."""
    pack = load_locale(locale, locales_dir)
    msgs = pack.messages
    issues: list[LintIssue] = []

    # Optional Layer-0 OpenFacts GTIN brand verification (runs even without a live page URL)
    if open_facts_client is not None:
        raw_gtin = item.attributes.get("gtin")
        feed_brand_raw = item.attributes.get("brand")
        if isinstance(raw_gtin, str) and raw_gtin.strip():
            of_prod = await open_facts_client.lookup_gtin_auto(
                raw_gtin.strip(), category=item.category
            )
            if (
                of_prod is not None
                and of_prod.brands
                and isinstance(feed_brand_raw, str)
                and feed_brand_raw.strip()
            ):
                reg_norm = normalize_text(of_prod.brands)
                feed_norm = normalize_text(feed_brand_raw)
                if (
                    reg_norm
                    and feed_norm
                    and feed_norm not in reg_norm
                    and reg_norm not in feed_norm
                ):
                    issues.append(
                        LintIssue(
                            item_id=item.item_id,
                            code="OPEN_FACTS_BRAND_MISMATCH",
                            severity="warning",
                            message=msgs["issue_open_facts_brand_mismatch"].format(
                                registry_brand=of_prod.brands,
                                feed_brand=feed_brand_raw.strip(),
                            ),
                            field="brand",
                        )
                    )

    if not item.url:
        return issues

    check_today = (now or datetime.now(UTC)).date()
    try:
        doc = await fetcher.fetch(item.url)
    except BazaarRadarError as exc:
        issues.append(
            LintIssue(
                item_id=item.item_id,
                code="DESTINATION_FETCH_SKIPPED",
                severity="warning",
                message=msgs["issue_destination_fetch_skipped"].format(
                    error_code=exc.problem.type.rsplit("/", 1)[-1],
                    detail=exc.problem.title,
                ),
                field="url",
            )
        )
        return issues

    if doc.status_code >= 400:
        issues.append(
            LintIssue(
                item_id=item.item_id,
                code="DESTINATION_HTTP_ERROR",
                severity="error",
                message=msgs["issue_destination_http_error"].format(status_code=doc.status_code),
                field="url",
            )
        )
        return issues

    structured = extract_structured_page_data(doc.raw_html)
    issues.extend(
        _check_zero_llm_spec_parity(
            item,
            structured,
            locale=locale,
            locales_dir=locales_dir,
            msg_template=msgs["issue_destination_spec_mismatch"],
        )
    )

    if not structured.offers:
        return issues

    live_offer = structured.offers[0]

    # Price drift check
    live_price_raw = live_offer.get("price") or live_offer.get("lowPrice")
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
        cleaned_price = str(live_price_raw).replace(",", "").strip()
        try:
            live_price: float | None = float(cleaned_price)
        except ValueError:
            parsed_live = parse_money(
                str(live_price_raw),
                locale=pack.locale,
                convert_rial_to_toman=False,
                locales_dir=locales_dir,
            )
            live_price = float(parsed_live.amount_minor) if parsed_live is not None else None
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

    # Stock mismatch check (handles schema.org URLs as well as OpenGraph "out of stock" / "oos")
    availability = str(live_offer.get("availability", "")).lower().replace("_", "").replace(" ", "")
    if item.in_stock and ("outofstock" in availability or availability == "oos"):
        issues.append(
            LintIssue(
                item_id=item.item_id,
                code="OUT_OF_STOCK_MISMATCH",
                severity="error",
                message=msgs["issue_out_of_stock_mismatch"],
                field="in_stock",
            )
        )

    # Google 2026 strict Offer.priceValidUntil expiry guard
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
            and feed_gtin.strip() not in structured.gtins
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
