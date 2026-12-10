"""Security & live-HTTP integration tests for the MIOU-Safe UCP-over-MCP server."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi.testclient import TestClient

from bazaar_radar.evidence.prov_receipt import verify_decision_receipt
from bazaar_radar.mcp_server.server import TOOL_NAMES, create_mcp_server
from bazaar_radar.models import SignedDecisionReceipt
from bazaar_radar.web_api.app import create_app

MCP_HEADERS = {
    "Accept": "application/json, text/event-stream",
    "Content-Type": "application/json",
}


async def test_mcp_server_declares_all_7_tools_with_miou_annotations() -> None:
    server = create_mcp_server()
    tools = await server.list_tools()
    by_name = {t.name: t for t in tools}

    assert set(by_name) == set(TOOL_NAMES)
    assert len(by_name) == 9

    for name, tool in by_name.items():
        assert tool.annotations is not None, f"Tool '{name}' missing MIOU annotations"
        assert tool.annotations.read_only_hint is not None
        assert tool.annotations.destructive_hint is False
        assert tool.annotations.idempotent_hint is True
        assert tool.annotations.open_world_hint is not None
        assert tool.input_schema is not None
        assert tool.output_schema is not None

    # Only checkout link creation is non-read-only; all 6 others are read-only
    assert by_name["bazaar_create_checkout_link"].annotations is not None
    assert by_name["bazaar_create_checkout_link"].annotations.read_only_hint is False
    for ro_name in TOOL_NAMES:
        if ro_name != "bazaar_create_checkout_link":
            ann = by_name[ro_name].annotations
            assert ann is not None and ann.read_only_hint is True


def test_ucp_well_known_manifest_endpoint() -> None:
    with TestClient(create_app()) as client:
        resp = client.get("/.well-known/ucp")
        assert resp.status_code == 200
        data = resp.json()
        assert data["ucp_version"] == "2026-01"
        assert "en" in data["supported_locales"]
        assert "fa" in data["supported_locales"]
        assert data["mcp_streamable_http"]["stateless_json"] is True
        assert data["mcp_streamable_http"]["security_profile"] == "MIOU-Safe-v1"
        assert set(data["capabilities"]) == set(TOOL_NAMES)
        assert data["security_invariants"]["reads_browser_cookies"] is False


def test_live_http_mcp_initialize_list_and_tool_calls() -> None:
    """Real HTTP integration test exercising FastAPI lifespan + mounted POST /mcp/."""
    with TestClient(create_app()) as client:
        # 1. initialize
        init_resp = client.post(
            "/mcp/",
            headers=MCP_HEADERS,
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-03-26",
                    "capabilities": {},
                    "clientInfo": {"name": "pytest-client", "version": "1.0.0"},
                },
            },
        )
        assert init_resp.status_code == 200
        init_json = init_resp.json()
        assert init_json["id"] == 1
        assert "result" in init_json
        assert init_json["result"]["serverInfo"]["name"] == "bazaar-radar"

        # 2. tools/list
        list_resp = client.post(
            "/mcp/",
            headers=MCP_HEADERS,
            json={"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
        )
        assert list_resp.status_code == 200
        tools_payload: list[dict[str, Any]] = list_resp.json()["result"]["tools"]
        assert {t["name"] for t in tools_payload} == set(TOOL_NAMES)

        # 3. tools/call -> bazaar_normalize_query
        norm_resp = client.post(
            "/mcp/",
            headers=MCP_HEADERS,
            json={
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "bazaar_normalize_query",
                    "arguments": {
                        "query": "شارژر فست شارژ تایپ سی ۲.۵ میلیون تومان",
                        "locale": "fa",
                    },
                },
            },
        )
        assert norm_resp.status_code == 200
        norm_result = norm_resp.json()["result"]
        assert norm_result.get("isError", False) is False
        norm_structured = norm_result["structuredContent"]
        assert "fast_charging" in norm_structured["canonical_terms"]
        assert norm_structured["extracted_money"]["amount_minor"] == 2_500_000
        assert norm_structured["extracted_money"]["currency"] == "IRT"

        # 4. tools/call -> bazaar_verify_offer_evidence (Ed25519 SignedDecisionReceipt)
        now = datetime.now(UTC)
        verify_resp = client.post(
            "/mcp/",
            headers=MCP_HEADERS,
            json={
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "bazaar_verify_offer_evidence",
                    "arguments": {
                        "seller_key": "seller-tehran-42",
                        "variant_id": "gan-65w-usbc",
                        "price_text": "1,450,000 تومان",
                        "locale": "fa",
                        "claims": [
                            {
                                "claim_key": "wattage_w",
                                "claim_label_i18n": {"en": "65W PD", "fa": "۶۵ وات"},
                                "status": "verified_by_manufacturer",
                                "source_uri": "https://manufacturer.example/specs/65w",
                                "observed_at": now.isoformat(),
                                "expires_at": (now + timedelta(hours=24)).isoformat(),
                                "confidence": 0.99,
                            }
                        ],
                    },
                },
            },
        )
        assert verify_resp.status_code == 200
        verify_result = verify_resp.json()["result"]
        assert verify_result.get("isError", False) is False
        structured = verify_result["structuredContent"]
        assert structured["signature_valid"] is True
        assert structured["verified_ratio"] == 1.0
        receipt = SignedDecisionReceipt.model_validate(structured["receipt"], strict=False)
        assert verify_decision_receipt(receipt, structured["public_key_b64"]) is True
