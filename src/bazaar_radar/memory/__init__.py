"""Bounded self-improving memory engine (<= 100 MB invariant)."""

from __future__ import annotations

from bazaar_radar.memory.bayesian_trust import (
    SellerTrustState,
    compute_truth_score,
    update_seller_trust,
)
from bazaar_radar.memory.dspy_optimizer import DspyOptimizationGateResult, DspyPromptOptimizer
from bazaar_radar.memory.ephemeral_buffer import EphemeralBuffer, hash_actor
from bazaar_radar.memory.rolling_bloom import CategoryPartitionedSlopFilter, RollingSlopIndex
from bazaar_radar.memory.sleep_consolidator import ConsolidationReport, SleepTimeConsolidator
from bazaar_radar.memory.sqlite_store import SqliteCompactMemoryStore

__all__ = [
    "CategoryPartitionedSlopFilter",
    "ConsolidationReport",
    "DspyOptimizationGateResult",
    "DspyPromptOptimizer",
    "EphemeralBuffer",
    "RollingSlopIndex",
    "SellerTrustState",
    "SleepTimeConsolidator",
    "SqliteCompactMemoryStore",
    "compute_truth_score",
    "hash_actor",
    "update_seller_trust",
]
