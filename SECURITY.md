# Security Policy — Bazaar Radar (`MIOU-Safe-v1`)

Bazaar Radar is designed from Commit #1 as a **public Apache-2.0 Open-Core** toolkit safe for autonomous AI agents operating on untrusted web commerce inputs.

## 1. MIOU-Safe MCP Invariants (CI-Enforced)

- **Zero Browser Cookie / Local Profile Reads:** Importing or referencing cookie extractors (`browser_cookie3`, `rookiepy`, `pycookiecheat`, `Chrome/User Data`) fails CI via `tests/security/test_open_core_boundary.py`.
- **Zero Hardcoded Secrets & Zero Proprietary Coupling:** Enforced on every commit via `gitleaks` (`.gitleaks.toml`) and `test_open_core_boundary.py`.
- **Zero-Retention Media:** Uploaded images/screenshots are never persisted to disk beyond request memory.
- **Explicit Tool Annotations & Schemas:** All 7 MCP tools declare explicit `readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`, `inputSchema`, and `outputSchema` (enforced by `tests/security/test_mcp_miou.py`).
- **DNS-Rebinding Protection on `/mcp/`:** Streamable HTTP endpoints enforce `TransportSecuritySettings` host/origin allowlists.

## 2. Fail-Closed Outbound Networking (`SSRFGuard` + `SafeFetcher`)

- Every outbound URL and every HTTP redirect hop (`max_redirects=3`) is validated via non-blocking async DNS resolution (`SSRFGuard.validate_url_async`).
- Any non-HTTP(S) scheme or resolved IP that is not globally routable (loopback, RFC1918 private, link-local / cloud metadata `169.254.169.254`, IPv6 ULA `fc00::/7`, IPv4-mapped IPv6 `::ffff:127.0.0.1`, multicast, or empty/failed DNS) is rejected with an `RFC 9457` `ProblemDetails` error.
- `SafeFetcher` respects `robots.txt`, enforces per-domain rate limiting + `asyncio.Semaphore` backpressure, and never bypasses CAPTCHAs or authentication walls.

## 3. Anti-Poisoning & Cryptographic Integrity

- **Anti-Poisoning Quorum:** `SleepTimeConsolidator` hashes session identifiers via one-way `SHA-256` (zero raw PII stored) and promotes learned synonyms only when `distinct_actors >= 5`.
- **Signed W3C PROV-O Receipts:** `bazaar_verify_offer_evidence` emits deterministic RFC 8785-style canonical JSON receipts signed with `Ed25519` (`SignedDecisionReceipt`), verifiable offline using the returned `public_key_b64`.
- **XXE-Safe XML Parsing:** RSS and YouTube timedtext XML parsers run with `resolve_entities=False, no_network=True`.

## 4. Reporting a Vulnerability

Please report security vulnerabilities privately via GitHub Security Advisories on `https://github.com/AvidGroup-Rep/bazaar-radar` rather than opening a public issue. Include reproduction steps, affected commit/version, and impact. We target an initial response within 48 hours.
