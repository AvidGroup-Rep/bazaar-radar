"""Verify exported canonical JSON schemas in docs/schemas/ match Pydantic models."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import BaseModel

from bazaar_radar.linter.models import LintReport
from bazaar_radar.mcp_server.ucp_manifest import UcpManifest
from bazaar_radar.models import SignedDecisionReceipt

SCHEMAS_DIR = Path(__file__).resolve().parents[2] / "docs" / "schemas"


@pytest.mark.parametrize(
    ("filename", "model_cls"),
    [
        ("signed_decision_receipt.schema.json", SignedDecisionReceipt),
        ("lint_report.schema.json", LintReport),
        ("ucp_manifest.schema.json", UcpManifest),
    ],
)
def test_exported_json_schema_matches_pydantic_model(
    filename: str, model_cls: type[BaseModel]
) -> None:
    schema_path = SCHEMAS_DIR / filename
    assert schema_path.is_file(), f"Missing exported schema: {schema_path}"
    disk_schema = json.loads(schema_path.read_text(encoding="utf-8"))
    live_schema = model_cls.model_json_schema()
    assert disk_schema == live_schema
