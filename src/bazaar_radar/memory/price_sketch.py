"""Streaming relative-error quantile sketch (DDSketch-style) for category price bands.

Tracks online category price distributions (p10/p50/p90) in ~1-2 KB per category
with O(1) updates, mergeability across workers, and configurable relative accuracy
across arbitrary currency scales (USD, EUR, IRT, IRR, IDR, INR, RUB, BRL).
"""

from __future__ import annotations

import math
import struct
from typing import Self


class LogQuantileSketch:
    """Compact logarithmic-bucket quantile sketch (DDSketch-style, zero external deps).

    Default `relative_accuracy=0.01` guarantees quantile estimates within 1% relative
    error while storing only populated integer buckets (~8 bytes per bucket).
    """

    __slots__ = ("_alpha", "_buckets", "_count", "_gamma", "_log_gamma", "_max_val", "_min_val")

    _HEADER_STRUCT = struct.Struct("<dQddI")  # alpha, count, min_val, max_val, num_buckets
    _BUCKET_STRUCT = struct.Struct("<iQ")  # signed bucket index, uint64 count

    def __init__(self, *, relative_accuracy: float = 0.01) -> None:
        if not (0.0005 <= relative_accuracy <= 0.25):
            raise ValueError("relative_accuracy must be between 0.0005 and 0.25.")
        self._alpha = relative_accuracy
        self._gamma = (1.0 + relative_accuracy) / (1.0 - relative_accuracy)
        self._log_gamma = math.log(self._gamma)
        self._buckets: dict[int, int] = {}
        self._count = 0
        self._min_val = math.inf
        self._max_val = 0.0

    @property
    def count(self) -> int:
        return self._count

    @property
    def relative_accuracy(self) -> float:
        return self._alpha

    @property
    def bucket_count(self) -> int:
        return len(self._buckets)

    def _bucket_index(self, value: float) -> int:
        return math.ceil(math.log(value) / self._log_gamma)

    def _bucket_value(self, idx: int) -> float:
        return (2.0 * (self._gamma**idx)) / (self._gamma + 1.0)

    def add(self, value: float, *, weight: int = 1) -> None:
        """Insert a positive price observation in O(1)."""
        if value <= 0.0 or not math.isfinite(value) or weight <= 0:
            return
        idx = self._bucket_index(value)
        self._buckets[idx] = self._buckets.get(idx, 0) + weight
        self._count += weight
        if value < self._min_val:
            self._min_val = value
        if value > self._max_val:
            self._max_val = value

    def merge(self, other: LogQuantileSketch) -> None:
        """Merge another sketch with matching accuracy (commutative & associative)."""
        if abs(self._alpha - other._alpha) > 1e-12:
            raise ValueError("Cannot merge sketches with different relative_accuracy.")
        if other._count == 0:
            return
        for idx, cnt in other._buckets.items():
            self._buckets[idx] = self._buckets.get(idx, 0) + cnt
        self._count += other._count
        if other._min_val < self._min_val:
            self._min_val = other._min_val
        if other._max_val > self._max_val:
            self._max_val = other._max_val

    def quantile(self, q: float) -> float | None:
        """Return the estimated quantile in [0.0, 1.0], or None if empty."""
        if self._count == 0:
            return None
        if q <= 0.0:
            return self._min_val
        if q >= 1.0:
            return self._max_val
        rank = q * (self._count - 1)
        cumulative = 0
        for idx in sorted(self._buckets):
            cumulative += self._buckets[idx]
            if cumulative > rank:
                est = self._bucket_value(idx)
                return max(self._min_val, min(self._max_val, est))
        return self._max_val

    def median(self) -> float | None:
        return self.quantile(0.5)

    def is_scale_outlier(
        self,
        price: float,
        *,
        min_samples: int = 5,
        ratio_threshold: float = 5.0,
    ) -> bool:
        """Return True if `price` deviates >= ratio_threshold (e.g. ~10x currency typo)."""
        if self._count < min_samples or price <= 0.0:
            return False
        med = self.median()
        if med is None or med <= 0.0:
            return False
        ratio = price / med
        return ratio >= ratio_threshold or ratio <= (1.0 / ratio_threshold)

    def to_bytes(self) -> bytes:
        """Serialize into a compact binary blob (~1-2 KB for typical e-commerce categories)."""
        min_v = self._min_val if self._count > 0 else 0.0
        parts = [
            self._HEADER_STRUCT.pack(
                self._alpha, self._count, min_v, self._max_val, len(self._buckets)
            )
        ]
        for idx, cnt in sorted(self._buckets.items()):
            parts.append(self._BUCKET_STRUCT.pack(idx, cnt))
        return b"".join(parts)

    @classmethod
    def from_bytes(cls, data: bytes) -> Self:
        """Deserialize a sketch previously saved with `to_bytes()`."""
        header_sz = cls._HEADER_STRUCT.size
        if len(data) < header_sz:
            raise ValueError("Truncated LogQuantileSketch binary blob.")
        alpha, count, min_v, max_v, num_buckets = cls._HEADER_STRUCT.unpack_from(data, 0)
        sketch = cls(relative_accuracy=alpha)
        sketch._count = count
        sketch._min_val = min_v if count > 0 else math.inf
        sketch._max_val = max_v
        offset = header_sz
        step = cls._BUCKET_STRUCT.size
        if len(data) < offset + num_buckets * step:
            raise ValueError("Truncated bucket payload in LogQuantileSketch blob.")
        for _ in range(num_buckets):
            idx, cnt = cls._BUCKET_STRUCT.unpack_from(data, offset)
            sketch._buckets[idx] = cnt
            offset += step
        return sketch
