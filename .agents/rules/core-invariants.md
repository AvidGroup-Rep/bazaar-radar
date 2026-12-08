---
trigger: always_on
description: Hard architectural, security, and Open-Core isolation invariants for bazaar-radar.
---

# Core Invariants (`bazaar-radar`)

1. **Public-First Hygiene:** Never commit `.env`, API keys, private hostnames, proprietary marketplace internals, or browser-cookie readers. Run `tests/security/test_open_core_boundary.py` on every phase.
2. **Strict Typing:** All Python code under `src/` and `tests/` must pass `mypy --strict`. Use `Pydantic v2` models with `ConfigDict(strict=True, frozen=True)` for domain DTOs crossing module boundaries.
3. **Deterministic Core:** Currency math (`IRR`/`IRT`/`USD`/`EUR`), Bayesian trust decay, SimHash/MinHash dedup, outlier detection, regret scoring, and `Ed25519` receipt signing must be pure deterministic Python with unit + Hypothesis tests.
4. **Fail-Closed Networking:** Every `httpx` request in `fetcher.py` and `destination_check.py` must enforce `SSRFGuard` on initial URL and every redirect, explicit connect/read timeouts, `asyncio.Semaphore`, and `robots.txt` checks.
5. **Bounded Memory:** Never store unbounded raw logs. Enforce `ephemeral_events.expires_at` (`48h` TTL) and `slop_fingerprints` hard cap (`500,000` rows LRU).
6. **Multilingual Discipline:** Never hardcode English-only or Persian-only regexes inside `src/bazaar_radar/normalizer/` or `linter/`. Load all locale-specific terms, currency rules, slop patterns, category specs, and user-facing messages from `locales/{lang}/`.
7. **Sequential Phase Execution:** Complete and verify each phase in `EXECUTION_CHECKLIST.md` before starting the next phase. Update checkboxes only after actual command execution passes.
