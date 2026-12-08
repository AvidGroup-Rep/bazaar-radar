# Bazaar Radar

**Apache-2.0 Open-Core** multilingual agentic commerce intelligence, anti-slop verification, merchant feed linter, bounded self-improving memory (`<= 100 MB`), counterfactual regret analysis, and `UCP-over-MCP` (`MIOU-Safe-v1`) toolkit.

> Languages: **English** | [فارسی (Persian RTL)](README.fa.md) | [العربية (Starter)](docs/i18n/ar/README.md) | [Türkçe (Starter)](docs/i18n/tr/README.md)

---

## Why Bazaar Radar? (Honest Comparison)

| Capability | Bazaar Radar (Open-Core) | Unofficial Scrapers / Cookie-Based MCPs | Raw LLM Wrappers |
| :--- | :---: | :---: | :---: |
| **MIOU-Safe (Zero browser cookies / profiles)** | Yes (CI-enforced) | No (reads local Chrome cookies) | N/A |
| **Fail-closed SSRF guard across redirects** | Yes (`SSRFGuard`) | Rarely | No |
| **Deterministic `IRR`/`IRT`/`USD`/`EUR` math** | Yes (`Decimal` + Hypothesis) | Partial / brittle regex | Hallucination-prone |
| **10x Rial/Toman feed outlier detection** | Yes (category median IQR) | No | Unreliable |
| **Anti-slop SimHash + MinHashLSH + Review Rings** | Yes (`< 5 ms` 20-doc batch) | No | High token cost |
| **Cryptographic `W3C PROV-O` `Ed25519` receipts** | Yes (`< 1 ms` sign+verify) | No | No |
| **Bounded self-improving memory (`<= 100 MB`)** | Yes (`48h` TTL + `Quorum >= 5`) | Unbounded logs | Stateless |
| **Zero-bias offer ranking (sponsored-immune)** | Yes (regression-gated) | No | Prompt-injectable |

---

## Quickstart

```bash
uv sync --dev

# 1. Lint a Persian merchant feed (detects 10x Rial/Toman errors, missing specs & vague claims)
uv run bazaar-radar lint tests/fixtures/sample_feed_fa.json --lang fa

# 2. Lint with live destination JSON-LD schema.org/Offer check (optional JIT flag)
uv run bazaar-radar lint tests/fixtures/sample_feed_en.json --lang en --check-destination

# 3. Normalize multilingual commerce queries & parse currency deterministically
uv run bazaar-radar normalize "Fast charge Type-C powerbank under $49.99" --lang en
uv run bazaar-radar normalize "شارژر فست شارژ تایپ سی تا ۲.۵ میلیون تومان" --lang fa

# 4. Run offline Sleep-Time Consolidator (48h TTL purge + Quorum >= 5 synonym promotion)
uv run bazaar-radar consolidate

# 5. Start FastAPI Web Linter (/linter) + UCP Manifest (/.well-known/ucp) + Streamable HTTP MCP (/mcp/)
uv run bazaar-radar serve --host 127.0.0.1 --port 8088
```

### Real CLI Output Examples

**English (`normalize`):**
```json
{
  "original_query": "Fast charge Type-C powerbank under $49.99",
  "locale": "en",
  "normalized_text": "fast charge type-c powerbank under $49.99",
  "expanded_text": "fast_charging usb_c power_bank under $49.99",
  "canonical_terms": ["fast_charging", "usb_c", "power_bank"],
  "extracted_money": {
    "amount_minor": 4999,
    "currency": "USD",
    "original_text": "Fast charge Type-C powerbank under $49.99",
    "was_converted_from_rial": false,
    "confidence": 0.98
  }
}
```

**Persian (`lint tests/fixtures/sample_feed_fa.json --lang fa`):**
```text
                  گزارش بررسی کیفیت فید فروشنده — بازار رادار
┌──────────┬──────────┬───────────────────────────┬────────────────────────────────────────┐
│ Item ID  │ Severity │ Code                      │ Message                                │
├──────────┼──────────┼───────────────────────────┼────────────────────────────────────────┤
│ fa-chg-2 │ error    │ CURRENCY_SCALE_MISMATCH_… │ قیمت حدود ۱۰ برابر با میانه دسته‌بندی… │
│ fa-chg-2 │ error    │ MISSING_REQUIRED_SPEC     │ مشخصه فنی الزامی دسته‌بندی وارد نشده…  │
│ fa-chg-2 │ warning  │ VAGUE_CLAIM_WITHOUT_SPEC  │ عبارت مبهم «فست شارژ» بدون ذکر wattage │
└──────────┴──────────┴───────────────────────────┴────────────────────────────────────────┘
```

---

## Install as an Agent Skill (Antigravity / Codex / Claude Code / Cursor / Gemini CLI)

`bazaar-radar` ships with the open Agent Skills specification in both `.agents/skills/bazaar-radar/SKILL.md` and `skills/bazaar-radar/SKILL.md`, plus bundled locale packs so it runs from **any** workspace via `uvx` or `uv tool install`.

### 1. One-Command Universal Skill Install (`skills.sh`)
Works across **Google Antigravity**, **OpenAI Codex**, **Claude Code**, **Cursor**, and **Gemini CLI**:
```bash
npx skills add AvidGroup-Rep/bazaar-radar
```

### 2. Install the Global CLI & MCP Binary (Recommended)
```bash
# Install `bazaar-radar` globally (no local clone needed)
uv tool install git+https://github.com/AvidGroup-Rep/bazaar-radar.git

# Verify from any directory
bazaar-radar normalize "Fast charge Type-C powerbank under $49.99" --lang en
```

### 3. Manual Skill Placement (Without `npx`)
Copy `skills/bazaar-radar/` into your agent's skill directory:
- **Google Antigravity / OpenAI Codex / Cursor (Workspace):** `<your-project>/.agents/skills/bazaar-radar/`
- **Google Antigravity / Codex (Global):** `~/.agents/skills/bazaar-radar/`
- **Claude Code (Global):** `~/.claude/skills/bazaar-radar/`

---

## Copy-Paste MCP Client Configurations (`MIOU-Safe-v1`)

Bazaar Radar exposes **7 strictly annotated MCP tools** (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`, `inputSchema`, `outputSchema`) over both `stdio` and Streamable HTTP (`POST /mcp/`).

### Google Antigravity (`mcp_config.json`) & Claude Desktop (`claude_desktop_config.json`)
Zero-clone setup using `uvx`:
```json
{
  "mcpServers": {
    "bazaar-radar": {
      "command": "uvx",
      "args": [
        "--from",
        "git+https://github.com/AvidGroup-Rep/bazaar-radar.git",
        "bazaar-radar",
        "mcp",
        "--transport",
        "stdio"
      ]
    }
  }
}
```

### OpenAI Codex (`~/.codex/config.toml`)
```toml
[mcp_servers.bazaar-radar]
command = "uvx"
args = ["--from", "git+https://github.com/AvidGroup-Rep/bazaar-radar.git", "bazaar-radar", "mcp", "--transport", "stdio"]
```

### Cursor (`.cursor/mcp.json` — Streamable HTTP or TypeScript Bridge)
```json
{
  "mcpServers": {
    "bazaar-radar-http": {
      "url": "http://127.0.0.1:8088/mcp/"
    },
    "bazaar-radar-ts-bridge": {
      "command": "node",
      "args": ["/path/to/bazaar-radar/packages/mcp-ts-bridge/dist/index.js"],
      "env": {
        "BAZAAR_RADAR_MCP_URL": "http://127.0.0.1:8088/mcp/"
      }
    }
  }
}
```

---

## Documentation & Exported Schemas

- [Architecture (`en`)](docs/i18n/en/architecture.md) · [معماری (`fa`)](docs/i18n/fa/architecture.md)
- [MCP & UCP Guide (`en`)](docs/i18n/en/mcp-guide.md) · [راهنمای MCP (`fa`)](docs/i18n/fa/mcp-guide.md)
- [Merchant Feed Linter (`en`)](docs/i18n/en/linter-guide.md) · [فید لینتر (`fa`)](docs/i18n/fa/linter-guide.md)
- [Bounded Learning Brain (`en`)](docs/i18n/en/learning-brain.md) · [مغز خودبهبودگر (`fa`)](docs/i18n/fa/learning-brain.md)
- [Adding a New Locale Pack](docs/i18n/ADD_NEW_LOCALE.md)
- [Canonical JSON Schemas](docs/schemas/) (`signed_decision_receipt.schema.json`, `lint_report.schema.json`, `ucp_manifest.schema.json`)
- [Security Policy (`MIOU-Safe-v1`)](SECURITY.md) · [Contributing](CONTRIBUTING.md) · [Apache-2.0 License](LICENSE)
