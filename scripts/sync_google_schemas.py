"""Automated Google Product Taxonomy & Schema.org commerce spec sync + local schema exporter.

Monitors official upstream commerce specs without blind auto-commits:
1. Official Google Product Taxonomy (`taxonomy-with-ids.en-US.txt`) via ETag / SHA-256.
2. Official Schema.org latest JSON-LD (`schemaorg-current-https.jsonld`) properties for
   `Product`, `ProductGroup`, `Offer`, `MerchantReturnPolicy`, `OfferShippingDetails`,
   and `CategoryCode`.
3. Re-exports Bazaar Radar's own Pydantic JSON Schemas under `docs/schemas/`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

from bazaar_radar import __version__
from bazaar_radar.linter.models import LintReport
from bazaar_radar.mcp_server.ucp_manifest import UcpManifest
from bazaar_radar.models import SignedDecisionReceipt

REPO_ROOT = Path(__file__).resolve().parents[1]
SCHEMAS_DIR = REPO_ROOT / "docs" / "schemas"
BASELINE_PATH = SCHEMAS_DIR / "google_schema_baseline.json"

GOOGLE_TAXONOMY_URL = "https://www.google.com/basepages/producttype/taxonomy-with-ids.en-US.txt"
SCHEMAORG_RELEASES_API = "https://api.github.com/repos/schemaorg/schemaorg/releases/latest"
SCHEMAORG_RAW_TEMPLATE = (
    "https://raw.githubusercontent.com/schemaorg/schemaorg/main/"
    "data/releases/{version}/schemaorg-current-https.jsonld"
)
TRACKED_SCHEMAORG_TYPES: tuple[str, ...] = (
    "Product",
    "ProductGroup",
    "Offer",
    "MerchantReturnPolicy",
    "OfferShippingDetails",
    "CategoryCode",
)


def export_local_schemas(schemas_dir: Path = SCHEMAS_DIR) -> list[Path]:
    """Export canonical v0.4.0 JSON Schemas for Bazaar Radar public contracts."""
    schemas_dir.mkdir(parents=True, exist_ok=True)
    exports: list[tuple[str, dict[str, Any]]] = [
        ("lint_report.schema.json", LintReport.model_json_schema()),
        ("signed_decision_receipt.schema.json", SignedDecisionReceipt.model_json_schema()),
        ("ucp_manifest.schema.json", UcpManifest.model_json_schema()),
    ]
    written: list[Path] = []
    for filename, schema in exports:
        target = schemas_dir / filename
        target.write_text(
            json.dumps(schema, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        written.append(target)
    return written


def extract_schemaorg_type_properties(
    jsonld_doc: dict[str, Any],
    tracked_types: tuple[str, ...] = TRACKED_SCHEMAORG_TYPES,
) -> dict[str, list[str]]:
    """Extract sorted property names attached to each tracked commerce type in Schema.org."""
    graph = jsonld_doc.get("@graph", [])
    props_by_type: dict[str, set[str]] = {t: set() for t in tracked_types}
    target_ids = {f"schema:{t}": t for t in tracked_types}

    for node in graph:
        if not isinstance(node, dict):
            continue
        node_type = node.get("@type")
        is_prop = node_type == "rdf:Property" or (
            isinstance(node_type, list) and "rdf:Property" in node_type
        )
        if not is_prop:
            continue
        prop_id = str(node.get("@id", "")).removeprefix("schema:")
        if not prop_id:
            continue
        domains = node.get("schema:domainIncludes")
        if domains is None:
            continue
        domain_list = domains if isinstance(domains, list) else [domains]
        for dom in domain_list:
            dom_id = str(dom.get("@id", "")) if isinstance(dom, dict) else str(dom)
            if dom_id in target_ids:
                props_by_type[target_ids[dom_id]].add(prop_id)
    return {t: sorted(props_by_type[t]) for t in tracked_types}


def diff_baselines(old: dict[str, Any], new: dict[str, Any]) -> list[str]:
    """Compute human-readable diff lines between previous and newly fetched Google/Schema specs."""
    changes: list[str] = []
    old_tax = old.get("google_product_taxonomy", {})
    new_tax = new.get("google_product_taxonomy", {})
    if old_tax.get("sha256") != new_tax.get("sha256"):
        changes.append(
            f"- **Google Product Taxonomy changed:** `{old_tax.get('category_count', 0)}` -> "
            f"`{new_tax.get('category_count', 0)}` categories "
            f"(sha256 `{str(new_tax.get('sha256', ''))[:12]}`)"
        )

    old_props = old.get("schemaorg_properties", {})
    new_props = new.get("schemaorg_properties", {})
    for t_name in TRACKED_SCHEMAORG_TYPES:
        prev_set = set(old_props.get(t_name, []))
        curr_set = set(new_props.get(t_name, []))
        added = sorted(curr_set - prev_set)
        removed = sorted(prev_set - curr_set)
        if added:
            changes.append(f"- **Schema.org `{t_name}` added properties:** `{', '.join(added)}`")
        if removed:
            changes.append(
                f"- **Schema.org `{t_name}` removed properties:** `{', '.join(removed)}`"
            )
    return changes


def fetch_live_baseline(timeout_s: float = 30.0) -> dict[str, Any]:
    """Fetch official Google Product Taxonomy & Schema.org commerce type properties."""
    headers = {
        "User-Agent": f"bazaar-radar-schema-sync/{__version__}",
        "Accept": "application/vnd.github+json, application/json, text/plain",
    }
    with httpx.Client(timeout=timeout_s, follow_redirects=True, headers=headers) as client:
        tax_resp = client.get(GOOGLE_TAXONOMY_URL)
        tax_resp.raise_for_status()
        tax_text = tax_resp.text
        tax_lines = [ln for ln in tax_text.splitlines() if ln.strip() and not ln.startswith("#")]
        tax_sha = hashlib.sha256(tax_text.encode("utf-8")).hexdigest()

        rel_resp = client.get(SCHEMAORG_RELEASES_API)
        rel_resp.raise_for_status()
        tag = str(rel_resp.json().get("tag_name", "")).lstrip("v")
        sorg_url = SCHEMAORG_RAW_TEMPLATE.format(version=tag)
        sorg_resp = client.get(sorg_url)
        sorg_resp.raise_for_status()
        sorg_props = extract_schemaorg_type_properties(sorg_resp.json())

    return {
        "schema_baseline_version": __version__,
        "checked_at_utc": datetime.now(UTC).isoformat(),
        "google_product_taxonomy": {
            "source_url": GOOGLE_TAXONOMY_URL,
            "etag": tax_resp.headers.get("etag", ""),
            "category_count": len(tax_lines),
            "sha256": tax_sha,
        },
        "schemaorg_version": tag,
        "schemaorg_source_url": sorg_url,
        "schemaorg_properties": sorg_props,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sync Google & Schema.org commerce specs.")
    parser.add_argument(
        "--export-local", action="store_true", help="Export local Pydantic schemas."
    )
    parser.add_argument("--update-baseline", action="store_true", help="Fetch and write baseline.")
    parser.add_argument("--check", action="store_true", help="Check upstream drift vs baseline.")
    parser.add_argument("--report", type=Path, default=None, help="Optional Markdown diff output.")
    args = parser.parse_args(argv)

    if args.export_local:
        written = export_local_schemas()
        print(f"Exported {len(written)} local schemas to {SCHEMAS_DIR}")

    if args.update_baseline:
        fresh = fetch_live_baseline()
        BASELINE_PATH.write_text(
            json.dumps(fresh, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        print(
            f"Updated {BASELINE_PATH} "
            f"(taxonomy={fresh['google_product_taxonomy']['category_count']} categories)"
        )
        return 0

    if args.check:
        if not BASELINE_PATH.is_file():
            print(f"Baseline file missing: {BASELINE_PATH}", file=sys.stderr)
            return 2
        old = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
        fresh = fetch_live_baseline()
        diffs = diff_baselines(old, fresh)
        if not diffs:
            print("Google Product Taxonomy & Schema.org commerce specs match baseline (no drift).")
            return 0
        md = (
            "## Upstream Google / Schema.org Commerce Spec Update Detected\n\n"
            + "\n".join(diffs)
            + "\n\nRun `uv run python scripts/sync_google_schemas.py --update-baseline` "
            "after reviewing any required linter or WooCommerce JSON-LD updates.\n"
        )
        if args.report is not None:
            args.report.write_text(md, encoding="utf-8")
        print(md)
        return 3

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
