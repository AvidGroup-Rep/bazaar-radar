"""Open-Core Boundary & MIOU-Safe Hygiene Gate.

Ensures the public `bazaar-radar` repository stays 100% free of:
1. Hardcoded secrets or private credentials.
2. Browser-cookie / local-profile reading APIs (MIOU-Safe MCP invariant).
3. Proprietary/private plugin imports inside public core modules.
"""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"

FORBIDDEN_CODE_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "MIOU violation: browser cookie reader",
        re.compile(r"\b(browser_cookie3|rookiepy|pycookiecheat|Chrome/User Data)\b", re.IGNORECASE),
    ),
    (
        "Hardcoded secret literal",
        re.compile(
            r"""(?i)\b(api_key|bot_token|secret_key|ed25519_private_key)\s*=\s*["'][A-Za-z0-9_\-/+=]{20,}["']"""
        ),
    ),
    (
        "Private plugin coupling inside public core",
        re.compile(r"\b(commerce_brain|private_plugins|internal_marketplace_db)\b", re.IGNORECASE),
    ),
]


def _iter_source_files() -> list[Path]:
    if not SRC_DIR.exists():
        return []
    return [p for p in SRC_DIR.rglob("*.py") if p.is_file()]


def test_no_forbidden_patterns_in_public_source() -> None:
    violations: list[str] = []
    for file_path in _iter_source_files():
        content = file_path.read_text(encoding="utf-8")
        rel = file_path.relative_to(REPO_ROOT)
        for label, pattern in FORBIDDEN_CODE_PATTERNS:
            for match in pattern.finditer(content):
                line_no = content.count("\n", 0, match.start()) + 1
                violations.append(f"{rel}:{line_no} -> {label}")
    assert not violations, "Open-Core / MIOU boundary violations found:\n" + "\n".join(violations)


def test_env_file_not_committed() -> None:
    env_file = REPO_ROOT / ".env"
    assert not env_file.exists(), "Local .env file must never exist in tracked workspace root."
