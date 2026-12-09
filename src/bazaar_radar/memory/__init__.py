"""Scalable compact self-improving memory engine (default <= 100 MB, unlimited-capable)."""

from __future__ import annotations

from bazaar_radar.memory.bayesian_trust import (
    SellerTrustState,
    compute_truth_score,
    update_seller_trust,
)
from bazaar_radar.memory.dspy_optimizer import DspyOptimizationGateResult, DspyPromptOptimizer
from bazaar_radar.memory.ephemeral_buffer import EphemeralBuffer, hash_actor
from bazaar_radar.memory.price_sketch import LogQuantileSketch
from bazaar_radar.memory.rolling_bloom import (
    CategoryPartitionedSlopFilter,
    CompactSlotFilter,
    RollingSlopIndex,
)
from bazaar_radar.memory.sleep_consolidator import ConsolidationReport, SleepTimeConsolidator
from bazaar_radar.memory.sqlite_store import SqliteCompactMemoryStore, StorageLimits

__all__ = [
    "CategoryPartitionedSlopFilter",
    "CompactSlotFilter",
    "ConsolidationReport",
    "DspyOptimizationGateResult",
    "DspyPromptOptimizer",
    "EphemeralBuffer",
    "LogQuantileSketch",
    "RollingSlopIndex",
    "SellerTrustState",
    "SleepTimeConsolidator",
    "SqliteCompactMemoryStore",
    "StorageLimits",
    "compute_truth_score",
    "hash_actor",
    "update_seller_trust",
]
