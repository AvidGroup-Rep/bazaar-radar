"""Deterministic Anti-Slop engine: 64-bit SimHash clustering, MinHashLSH & slop scoring."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

import numpy as np
from datasketch import MinHash, MinHashLSH
from pydantic import BaseModel, ConfigDict, Field

from bazaar_radar.memory.rolling_bloom import CategoryPartitionedSlopFilter
from bazaar_radar.normalizer.engine import normalize_text
from bazaar_radar.normalizer.locale_loader import load_locale

_BIT_POWERS = np.uint64(1) << np.arange(64, dtype=np.uint64)


class DocumentInput(BaseModel):
    """Input document for anti-slop clustering and scoring."""

    model_config = ConfigDict(strict=True, frozen=True)

    doc_id: str = Field(min_length=1)
    text: str
    domain: str = ""


class ScoredDocument(BaseModel):
    """Anti-slop scored document with cluster assignment and SimHash."""

    model_config = ConfigDict(strict=True, frozen=True)

    doc_id: str
    simhash_64: str
    cluster_id: int
    weight: float = Field(ge=0.0, le=1.0)
    is_slop: bool
    is_duplicate: bool
    matched_slop_signals: list[str]


class AntiSlopClusterResult(BaseModel):
    """Summary of anti-slop deduplication across a batch of documents."""

    model_config = ConfigDict(strict=True, frozen=True)

    documents: list[ScoredDocument]
    unique_clusters: int
    slop_count: int


class ReviewPrefilterResult(BaseModel):
    """Streaming review/FAQ pre-filter result before LLM distillation (< 2 ms)."""

    model_config = ConfigDict(strict=True, frozen=True)

    category_id: str
    kept_documents: list[DocumentInput]
    total_input: int
    kept_count: int
    dropped_duplicate_count: int
    dropped_slop_count: int
    dropped_low_info_count: int = 0
    token_savings_ratio: float = Field(ge=0.0, le=1.0)


_TOKEN_RE = re.compile(r"\w+")
_USAGE_DURATION_RE = re.compile(
    r"(?:بعد\s+از|پس\s+از|\d+\s*(?:ماه|هفته|روز|سال)|چند\s*(?:ماه|هفته|روز)|"
    r"مدت(?:ی|یه)|استفاده\s*می\s*کن|after\s+\d+\s*(?:day|week|month|year)s?|"
    r"using\s+(?:it|this)\s+for)",
    re.IGNORECASE,
)
_CONCRETE_SIGNAL_RE = re.compile(
    r"(?:باتری|باطری|دوربین|صفحه|نمایشگر|داغ|حرارت|نویز|شارژ|شارژر|پورت|کابل|کیفیت\s+ساخت|"
    r"صدا|میکروفون|آنتن|سنگین|سبک|ضعیف|خراب|لگ|هنگ|تاچ|گارانتی|ولی|اما|فقط|ایراد|عیب|"
    r"نقطه\s*ضعف|بدنه|جنس|\d+\s*(?:وات|ساعت|درجه|درصد|گیگ|دقیقه|w|mah|gb|hz|hr|hours?)|"
    r"battery|camera|screen|display|heat|overheat|noise|charging|charger|port|cable|"
    r"build\s+quality|sound|mic|heavy|weak|defect|issue|lag|however|but|con|downside)",
    re.IGNORECASE,
)
_SHIPPING_FLUFF_RE = re.compile(
    r"(?:عالی\s*بود|خیلی\s*خوب|خوب\s*بود|زود\s*رسید|به\s*موقع\s*رسید|بسته\s*بندی|"
    r"ممنون\s*از|تشکر\s*از|پیشنهاد\s*می\s*کنم|راضی\s*ام|حرف\s*نداره|"
    r"great\s+product|fast\s+delivery|good\s+packaging|arrived\s+on\s+time|highly\s+recommend)",
    re.IGNORECASE,
)


def score_review_experience_density(text: str) -> float:
    """Score real buyer experience density in [0.0, 1.0] (< 0.05 ms, zero LLM).

    Drops fluff-only shipping praise ('عالی بود زود رسید') and prioritizes reviews with
    usage duration ('بعد از ۳ ماه استفاده') and concrete hardware/caveat observations.
    """
    norm = normalize_text(text)
    words = _TOKEN_RE.findall(norm)
    if len(words) < 4:
        return 0.0

    has_duration = bool(_USAGE_DURATION_RE.search(norm))
    has_concrete = bool(_CONCRETE_SIGNAL_RE.search(norm))
    if not has_duration and not has_concrete:
        if len(words) <= 12 and _SHIPPING_FLUFF_RE.search(norm):
            return 0.0
        return 0.15 if len(words) < 10 else 0.25

    score = 0.0
    if has_duration:
        score += 0.45
    if has_concrete:
        score += 0.35
    if len(words) >= 10:
        score += 0.20
    return round(min(1.0, score), 3)


def _shingles(normalized_text: str, k: int = 3) -> list[str]:
    tokens = _TOKEN_RE.findall(normalized_text)
    if len(tokens) < k:
        return tokens if tokens else [""]
    return [" ".join(tokens[i : i + k]) for i in range(len(tokens) - k + 1)]


def _simhash_from_shingles(shingles: list[str]) -> int:
    """Vectorized 64-bit SimHash over pre-computed shingles."""
    buf = b"".join(
        hashlib.blake2b(s.encode("utf-8"), digest_size=8).digest() for s in shingles
    )
    arr = np.frombuffer(buf, dtype=np.uint8).reshape(len(shingles), 8)
    # Reverse bytes to little-endian so bit index i matches (int_big >> i) & 1
    bits = np.unpackbits(arr[:, ::-1], axis=1, bitorder="little")
    ones = bits.sum(axis=0)
    threshold = (len(shingles) + 1) // 2
    mask = ones >= threshold
    return int(np.bitwise_or.reduce(_BIT_POWERS[mask])) if bool(mask.any()) else 0


def compute_simhash_64(text: str) -> int:
    """Compute a deterministic 64-bit SimHash over normalized 3-word shingles."""
    return _simhash_from_shingles(_shingles(normalize_text(text), k=3))


def hamming_distance(h1: int, h2: int) -> int:
    """Compute Hamming distance between two 64-bit SimHash integers."""
    return (h1 ^ h2).bit_count()


def _build_minhash_from_shingles(
    shingles: list[str],
    num_perm: int = 64,
    permutations: object | None = None,
    scheme: str | None = None,
) -> MinHash:
    if permutations is not None and scheme is not None:
        mh = MinHash(num_perm=num_perm, permutations=permutations, scheme=scheme)
    else:
        mh = MinHash(num_perm=num_perm)
    mh.update_batch([s.encode("utf-8") for s in shingles])
    return mh


class AntiSlopEngine:
    """Deterministic SimHash + MinHashLSH deduplication and locale-driven slop penalizer."""

    def __init__(
        self,
        locale: str = "en",
        *,
        hamming_threshold: int = 4,
        lsh_threshold: float = 0.75,
        num_perm: int = 64,
        locales_dir: Path | None = None,
    ) -> None:
        self._pack = load_locale(locale, locales_dir)
        self._hamming_threshold = hamming_threshold
        self._lsh_threshold = lsh_threshold
        self._num_perm = num_perm
        # Precompute LSH bands & MinHash permutations once to keep batch latency < 5ms
        _init_lsh = MinHashLSH(threshold=lsh_threshold, num_perm=num_perm)
        self._lsh_params: tuple[int, int] = (int(_init_lsh.b), int(_init_lsh.r))
        _base_mh = MinHash(num_perm=num_perm)
        self._minhash_permutations: object = _base_mh.permutations
        self._minhash_scheme: str = str(_base_mh.scheme)
        slop_cfg = self._pack.slop_patterns
        self._promo_phrases = [normalize_text(p) for p in slop_cfg["promotional_phrases"]]
        self._boilerplate_res = [re.compile(r) for r in slop_cfg["boilerplate_regexes"]]
        self._caveat_signals = [normalize_text(c) for c in slop_cfg["caveat_signals"]]

    def _detect_slop_from_norm(self, raw_text: str, norm_text: str) -> tuple[bool, list[str]]:
        matched: list[str] = []
        for phrase in self._promo_phrases:
            if phrase and phrase in norm_text:
                matched.append(phrase)
        for pattern in self._boilerplate_res:
            if pattern.search(raw_text) or pattern.search(norm_text):
                matched.append(pattern.pattern)

        has_caveat = any(sig in norm_text for sig in self._caveat_signals if sig)
        is_slop = bool(matched) and not has_caveat
        return is_slop, matched

    def detect_slop_signals(self, text: str) -> tuple[bool, list[str]]:
        """Check whether text matches locale slop patterns with zero caveat/negative signals."""
        return self._detect_slop_from_norm(text, normalize_text(text))

    def deduplicate_and_score(self, docs: list[DocumentInput]) -> AntiSlopClusterResult:
        """Cluster near-duplicates (SimHash Hamming <= 4 or MinHashLSH >= 0.75) and score slop."""
        lsh = MinHashLSH(
            threshold=self._lsh_threshold,
            num_perm=self._num_perm,
            params=self._lsh_params,
        )
        cluster_reps: list[tuple[int, int]] = []  # (cluster_id, simhash_int)
        lsh_key_to_cluster: dict[str, int] = {}
        scored: list[ScoredDocument] = []
        slop_count = 0

        for idx, doc in enumerate(docs):
            norm = normalize_text(doc.text)
            shingles = _shingles(norm, k=3)
            sh = _simhash_from_shingles(shingles)

            assigned_cluster: int | None = None
            for cid, rep_hash in cluster_reps:
                if hamming_distance(sh, rep_hash) <= self._hamming_threshold:
                    assigned_cluster = cid
                    break

            mh: MinHash | None = None
            if assigned_cluster is None:
                mh = _build_minhash_from_shingles(
                    shingles,
                    num_perm=self._num_perm,
                    permutations=self._minhash_permutations,
                    scheme=self._minhash_scheme,
                )
                lsh_hits = lsh.query(mh)
                if lsh_hits:
                    assigned_cluster = lsh_key_to_cluster[str(lsh_hits[0])]

            is_dup = assigned_cluster is not None
            if assigned_cluster is None:
                assigned_cluster = len(cluster_reps)
                cluster_reps.append((assigned_cluster, sh))
                lsh_key = f"{idx}:{doc.doc_id}"
                if mh is not None and lsh_key not in lsh_key_to_cluster:
                    lsh.insert(lsh_key, mh)
                    lsh_key_to_cluster[lsh_key] = assigned_cluster

            is_slop, signals = self._detect_slop_from_norm(doc.text, norm)
            if is_slop:
                slop_count += 1

            # Duplicate collapses into cluster weight 0.0; unique slop penalized to 0.15
            if is_dup:
                weight = 0.0
            elif is_slop:
                weight = 0.15
            else:
                weight = 1.0

            scored.append(
                ScoredDocument(
                    doc_id=doc.doc_id,
                    simhash_64=f"{sh:016x}",
                    cluster_id=assigned_cluster,
                    weight=weight,
                    is_slop=is_slop,
                    is_duplicate=is_dup,
                    matched_slop_signals=signals,
                )
            )

        return AntiSlopClusterResult(
            documents=scored,
            unique_clusters=len(cluster_reps),
            slop_count=slop_count,
        )

    def prefilter_for_distillation(
        self,
        docs: list[DocumentInput],
        *,
        category_id: str = "general",
        partition_filter: CategoryPartitionedSlopFilter | None = None,
        min_experience_density: float = 0.20,
        max_keep: int | None = None,
    ) -> ReviewPrefilterResult:
        """Drop copied/low-info reviews & slop in < 2 ms, keeping highest-density reviews."""
        cat_key = category_id.strip().lower() or "general"
        if not docs:
            return ReviewPrefilterResult(
                category_id=cat_key,
                kept_documents=[],
                total_input=0,
                kept_count=0,
                dropped_duplicate_count=0,
                dropped_slop_count=0,
                dropped_low_info_count=0,
                token_savings_ratio=0.0,
            )

        lsh = MinHashLSH(
            threshold=self._lsh_threshold,
            num_perm=self._num_perm,
            params=self._lsh_params,
        )
        local_hashes: list[int] = []
        kept_scored: list[tuple[float, int, DocumentInput]] = []
        dup_count = 0
        slop_count = 0
        low_info_count = 0
        total_chars = 0

        for idx, doc in enumerate(docs):
            char_len = max(1, len(doc.text))
            total_chars += char_len
            norm = normalize_text(doc.text)
            if len(norm) < 4:
                dup_count += 1
                continue

            # 0. Fast experience-density check drops fluff-only praise before hashing
            density = score_review_experience_density(norm)
            if min_experience_density > 0.0 and density < min_experience_density:
                low_info_count += 1
                continue

            shingles = _shingles(norm, k=3)
            sh = _simhash_from_shingles(shingles)

            # 1. Cross-product category-partitioned O(1) SimHash ring check
            if partition_filter is not None and partition_filter.has_near_duplicate(cat_key, sh):
                dup_count += 1
                continue

            # 2. Intra-batch SimHash + MinHashLSH check
            if any(hamming_distance(sh, h) <= self._hamming_threshold for h in local_hashes):
                dup_count += 1
                continue

            mh = _build_minhash_from_shingles(
                shingles,
                num_perm=self._num_perm,
                permutations=self._minhash_permutations,
                scheme=self._minhash_scheme,
            )
            if lsh.query(mh):
                dup_count += 1
                continue

            # 3. Drop pure advertorial / promotional slop with zero buyer caveats
            is_slop, _ = self._detect_slop_from_norm(doc.text, norm)
            if is_slop:
                slop_count += 1
                if partition_filter is not None:
                    partition_filter.check_and_add(cat_key, sh)
                continue

            local_hashes.append(sh)
            lsh.insert(f"{idx}:{doc.doc_id}", mh)
            if partition_filter is not None:
                partition_filter.check_and_add(cat_key, sh)
            kept_scored.append((density, idx, doc))

        # Rank highest buyer-experience density first; optionally cap to top-K for LLM budget
        kept_scored.sort(key=lambda item: (-item[0], item[1]))
        if max_keep is not None and max_keep >= 0:
            kept_scored = kept_scored[:max_keep]
        kept = [item[2] for item in kept_scored]

        kept_chars = sum(max(1, len(d.text)) for d in kept)
        saved_chars = max(0, total_chars - kept_chars)
        ratio = round(saved_chars / total_chars, 4) if total_chars > 0 else 0.0
        return ReviewPrefilterResult(
            category_id=cat_key,
            kept_documents=kept,
            total_input=len(docs),
            kept_count=len(kept),
            dropped_duplicate_count=dup_count,
            dropped_slop_count=slop_count,
            dropped_low_info_count=low_info_count,
            token_savings_ratio=min(1.0, max(0.0, ratio)),
        )
