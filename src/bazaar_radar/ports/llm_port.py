"""Optional LLM router port for synthesis and DSPy prompt calibration."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class ILlmRouter(Protocol):
    """Port for optional structured LLM completions (never used for deterministic math)."""

    async def complete_structured(
        self,
        tier: str,
        prompt: str,
        schema: type[Any],
        max_tokens: int = 1024,
    ) -> Any: ...
