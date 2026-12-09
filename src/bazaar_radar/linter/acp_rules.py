"""OpenAI/Stripe ACP (Agentic Commerce Protocol 2026) Product Feed Linter & Exporter (< 0.1 ms)."""

from __future__ import annotations

import json
from typing import Any

from bazaar_radar.linter.models import FeedItemInput, LintIssue
from bazaar_radar.normalizer.gs1 import validate_gtin

_PLACEHOLDER_VALUES: frozenset[str] = frozenset(
    {"n/a", "na", "unknown", "null", "none", "-", "--", "tbd", "نامشخص", "ندارد"}
)

_VALID_ACP_AVAILABILITY: frozenset[str] = frozenset(
    {"in_stock", "out_of_stock", "pre_order", "backorder", "unknown"}
)


def _is_placeholder(val: Any) -> bool:
    if val is None:
        return True
    if not isinstance(val, str):
        return False
    return val.strip().lower() in _PLACEHOLDER_VALUES or val.strip() == ""


def lint_acp_item(item: FeedItemInput) -> list[LintIssue]:
    """Validate a single FeedItemInput against OpenAI/Stripe ACP 2026 Product Feed rules."""
    issues: list[LintIssue] = []
    attrs = item.attributes

    # 1. Title max length (strict 150 chars in OpenAI ACP spec)
    if len(item.title) > 150:
        issues.append(
            LintIssue(
                item_id=item.item_id,
                code="ACP_TITLE_TOO_LONG",
                severity="error",
                field="title",
                message=(
                    f"ACP title exceeds 150 characters ({len(item.title)} chars); "
                    "ChatGPT Shopping feeds require concise <= 150-char titles."
                ),
            )
        )

    # 2. Description length check (<= 5000 chars)
    desc = attrs.get("description")
    if isinstance(desc, str) and len(desc) > 5000:
        issues.append(
            LintIssue(
                item_id=item.item_id,
                code="ACP_DESCRIPTION_TOO_LONG",
                severity="warning",
                field="description",
                message=f"ACP description exceeds 5000 characters ({len(desc)} chars).",
            )
        )

    # 3. Public product URL
    if not item.url or not item.url.startswith(("http://", "https://")):
        issues.append(
            LintIssue(
                item_id=item.item_id,
                code="ACP_MISSING_REQUIRED_FIELD",
                severity="error",
                field="url",
                message="ACP requires a publicly accessible absolute HTTP(S) product url.",
            )
        )

    # 4. Brand & Seller Name (strictly reject placeholder strings like N/A / Unknown / Null)
    brand = attrs.get("brand")
    if brand is None:
        issues.append(
            LintIssue(
                item_id=item.item_id,
                code="ACP_MISSING_REQUIRED_FIELD",
                severity="error",
                field="brand",
                message="ACP requires an official non-empty 'brand' attribute.",
            )
        )
    elif _is_placeholder(brand):
        issues.append(
            LintIssue(
                item_id=item.item_id,
                code="ACP_PLACEHOLDER_VALUE",
                severity="error",
                field="brand",
                message=f"ACP forbids placeholder brand values ('{brand}').",
            )
        )

    seller_name = attrs.get("seller_name")
    if seller_name is None:
        issues.append(
            LintIssue(
                item_id=item.item_id,
                code="ACP_MISSING_REQUIRED_FIELD",
                severity="error",
                field="seller_name",
                message="ACP requires 'seller_name' on every product row.",
            )
        )
    elif _is_placeholder(seller_name):
        issues.append(
            LintIssue(
                item_id=item.item_id,
                code="ACP_PLACEHOLDER_VALUE",
                severity="error",
                field="seller_name",
                message=f"ACP forbids placeholder seller_name values ('{seller_name}').",
            )
        )

    # 5. Image URL
    image_url = attrs.get("image_url")
    if not isinstance(image_url, str) or not image_url.startswith(("http://", "https://")):
        issues.append(
            LintIssue(
                item_id=item.item_id,
                code="ACP_MISSING_REQUIRED_FIELD",
                severity="error",
                field="image_url",
                message="ACP requires a publicly reachable absolute 'image_url'.",
            )
        )

    # 6. Availability enum check
    availability = attrs.get("availability")
    if availability is not None and str(availability) not in _VALID_ACP_AVAILABILITY:
        issues.append(
            LintIssue(
                item_id=item.item_id,
                code="ACP_INVALID_AVAILABILITY",
                severity="error",
                field="availability",
                message=(
                    f"ACP availability '{availability}' must be one of "
                    "in_stock, out_of_stock, pre_order, backorder, unknown."
                ),
            )
        )

    # 7. GTIN mathematical check-digit (or MPN fallback)
    gtin = attrs.get("gtin")
    mpn = attrs.get("mpn")
    if gtin is not None and str(gtin).strip() != "":
        gtin_res = validate_gtin(str(gtin))
        if not gtin_res.is_valid:
            issues.append(
                LintIssue(
                    item_id=item.item_id,
                    code="ACP_INVALID_GTIN",
                    severity="error",
                    field="gtin",
                    message=f"Invalid GTIN '{gtin}' ({gtin_res.reason}).",
                )
            )
    elif _is_placeholder(mpn):
        issues.append(
            LintIssue(
                item_id=item.item_id,
                code="ACP_MISSING_GTIN_OR_MPN",
                severity="warning",
                field="gtin",
                message=(
                    "Provide a valid GTIN (or brand + MPN) to maximize AI shopping "
                    "matching and ranking trust."
                ),
            )
        )

    # 8. Variant grouping structure
    has_vars = attrs.get("listing_has_variations")
    if has_vars is True:
        group_id = attrs.get("group_id")
        variant_dict = attrs.get("variant_dict")
        if not isinstance(group_id, str) or not group_id.strip() or group_id == item.item_id:
            issues.append(
                LintIssue(
                    item_id=item.item_id,
                    code="ACP_INVALID_VARIANT_STRUCTURE",
                    severity="error",
                    field="group_id",
                    message=(
                        "When listing_has_variations is true, 'group_id' must be present "
                        "and distinct from 'item_id'."
                    ),
                )
            )
        valid_vdict = False
        if isinstance(variant_dict, dict) and len(variant_dict) > 0:
            valid_vdict = True
        elif isinstance(variant_dict, str):
            try:
                parsed = json.loads(variant_dict)
                valid_vdict = isinstance(parsed, dict) and len(parsed) > 0
            except json.JSONDecodeError:
                valid_vdict = False
        if not valid_vdict:
            issues.append(
                LintIssue(
                    item_id=item.item_id,
                    code="ACP_INVALID_VARIANT_STRUCTURE",
                    severity="error",
                    field="variant_dict",
                    message=(
                        "When listing_has_variations is true, 'variant_dict' must be a "
                        "non-empty JSON object of variant attributes."
                    ),
                )
            )

    return issues


def export_acp_feed_record(
    item: FeedItemInput,
    *,
    default_currency: str = "USD",
    store_country: str = "US",
) -> dict[str, Any]:
    """Convert a FeedItemInput into an OpenAI/Stripe ACP-compliant JSONL record.

    Omits null optional fields strictly per ACP null-enforcement rules.
    """
    attrs = item.attributes
    cur = (item.currency or default_currency).upper()
    availability = str(
        attrs.get("availability") or ("in_stock" if item.in_stock else "out_of_stock")
    )
    price_str = f"{item.price} {cur}" if isinstance(item.price, (int, float)) else str(item.price)

    record: dict[str, Any] = {
        "item_id": item.item_id,
        "title": item.title[:150],
        "price": price_str,
        "availability": availability,
        "product_category": item.category,
        "store_country": str(attrs.get("store_country") or store_country),
        "is_eligible_search": bool(attrs.get("is_eligible_search", True)),
    }

    if item.url:
        record["url"] = item.url
    for opt_key in (
        "description",
        "brand",
        "seller_name",
        "image_url",
        "gtin",
        "mpn",
        "condition",
        "target_countries",
    ):
        val = attrs.get(opt_key)
        if val is not None and not _is_placeholder(val):
            record[opt_key] = val

    if attrs.get("listing_has_variations") is True:
        record["listing_has_variations"] = True
        if attrs.get("group_id"):
            record["group_id"] = str(attrs["group_id"])
        if attrs.get("variant_dict"):
            record["variant_dict"] = attrs["variant_dict"]
    else:
        record["listing_has_variations"] = False

    return record
