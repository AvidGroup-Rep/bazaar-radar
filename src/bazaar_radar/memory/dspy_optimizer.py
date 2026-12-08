"""Optional DSPy prompt optimizer strictly gated by Golden Calibration & Zero-Bias checks."""

from __future__ import annotations

import json
import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class DspyOptimizationGateResult(BaseModel):
    """Result of evaluating an optimized prompt/program candidate against the golden suite."""

    model_config = ConfigDict(strict=True, frozen=True)

    activated: bool
    baseline_score: float = Field(ge=0.0, le=1.0)
    candidate_score: float = Field(ge=0.0, le=1.0)
    zero_bias_passed: bool
    reason: str
    artifact_path: str | None = None
    retained_versions: int = 0


class DspyPromptOptimizer:
    """Gates DSPy candidates against the 50-case golden & zero-bias suite with versioned storage."""

    def __init__(
        self,
        *,
        min_improvement: float = 0.0,
        artifacts_dir: Path | None = None,
        max_versions: int = 3,
    ) -> None:
        self._min_improvement = min_improvement
        self._artifacts_dir = artifacts_dir
        self._max_versions = max(1, max_versions)

    @staticmethod
    def is_dspy_installed() -> bool:
        try:
            import dspy

            return dspy is not None
        except ImportError:
            return False

    def list_versions(self) -> list[Path]:
        """Return retained versioned JSON artifacts sorted oldest -> newest."""
        if self._artifacts_dir is None or not self._artifacts_dir.is_dir():
            return []
        return sorted(self._artifacts_dir.glob("prompt_v*.json"))

    def _persist_artifact(
        self,
        artifact: Any,
        *,
        baseline_score: float,
        candidate_score: float,
    ) -> tuple[str | None, int]:
        if self._artifacts_dir is None:
            return None, 0
        self._artifacts_dir.mkdir(parents=True, exist_ok=True)
        now = datetime.now(UTC)
        stamp = now.strftime("%Y%m%dT%H%M%S_%fZ")
        target = self._artifacts_dir / f"prompt_v{stamp}_{uuid.uuid4().hex[:6]}.json"
        record = {
            "activated_at": now.isoformat(),
            "baseline_score": baseline_score,
            "candidate_score": candidate_score,
            "artifact": artifact if artifact is not None else {},
        }
        target.write_text(
            json.dumps(record, indent=2, ensure_ascii=False, sort_keys=True),
            encoding="utf-8",
        )
        # Retain strictly the newest `max_versions` artifacts (bounded storage invariant)
        versions = self.list_versions()
        for obsolete in versions[: max(0, len(versions) - self._max_versions)]:
            obsolete.unlink(missing_ok=True)
        retained = self.list_versions()
        return str(target), len(retained)

    def evaluate_and_gate(
        self,
        *,
        baseline_evaluator: Callable[[], float],
        candidate_evaluator: Callable[[], float],
        zero_bias_check: Callable[[], bool],
        candidate_artifact: Any | None = None,
    ) -> DspyOptimizationGateResult:
        """Activate & persist candidate ONLY if zero-bias passes and score >= baseline + delta."""
        baseline = float(baseline_evaluator())
        candidate = float(candidate_evaluator())
        zero_bias_ok = bool(zero_bias_check())

        if not zero_bias_ok:
            return DspyOptimizationGateResult(
                activated=False,
                baseline_score=baseline,
                candidate_score=candidate,
                zero_bias_passed=False,
                reason="Rejected: candidate failed Zero-Bias Regression Gate.",
                retained_versions=len(self.list_versions()),
            )

        if candidate < baseline + self._min_improvement:
            return DspyOptimizationGateResult(
                activated=False,
                baseline_score=baseline,
                candidate_score=candidate,
                zero_bias_passed=True,
                reason="Rejected: candidate did not meet minimum golden calibration score.",
                retained_versions=len(self.list_versions()),
            )

        artifact_path, retained_count = self._persist_artifact(
            candidate_artifact,
            baseline_score=baseline,
            candidate_score=candidate,
        )
        return DspyOptimizationGateResult(
            activated=True,
            baseline_score=baseline,
            candidate_score=candidate,
            zero_bias_passed=True,
            reason="Activated: passed Golden Calibration and Zero-Bias Regression Gate.",
            artifact_path=artifact_path,
            retained_versions=retained_count,
        )
