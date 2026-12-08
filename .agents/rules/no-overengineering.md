---
trigger: always_on
description: Prevent over-engineering, premature abstraction, and bloated code.
---

# Anti-Over-Engineering Rules

1. **Smallest Working Design:** Implement only what is specified in `docs/TRD.md` for the active phase. Do not invent extra microservices, message brokers, ORMs where simple SQL suffices, or speculative abstractions.
2. **Flat & Readable Modules:** Prefer plain functions and small focused classes over deep inheritance trees. Use `typing.Protocol` only for the 5 defined ports in `src/bazaar_radar/ports/`.
3. **Zero Fake Implementations:** Never leave `pass`, `TODO`, `NotImplementedError`, or stubbed test assertions in completed phases. If a dependency like an external LLM is optional in offline tests, provide a clean deterministic mock only inside `tests/`.
4. **Fast Offline Tests:** All unit, security, golden, and storage-ceiling tests must run completely offline in under 15 seconds with zero paid API keys required.
5. **Clear Actionable Errors:** Every API/MCP/CLI error must return structured `ProblemDetails` (`RFC 9457`) with a concise `next_step` telling the caller or AI agent how to fix it.
