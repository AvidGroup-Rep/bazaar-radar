"""Deterministic, zero-LLM cross-site Product Entity Matcher (< 0.5 ms per item)."""

from __future__ import annotations

import hashlib
import re
from functools import lru_cache
from typing import Literal

import ahocorasick
from datasketch import MinHash, MinHashLSH
from pydantic import BaseModel, ConfigDict, Field

from bazaar_radar.normalizer.engine import normalize_text
from bazaar_radar.normalizer.gs1 import validate_gtin
from bazaar_radar.normalizer.locale_loader import (
    get_locale_overlay_version,
    load_locale,
)

# Brand aliases (Persian + English) -> canonical brand slug
_BRAND_ALIASES: dict[str, str] = {
    "samsung": "samsung",
    "سامسونگ": "samsung",
    "galaxy": "samsung",
    "گلکسی": "samsung",
    "apple": "apple",
    "اپل": "apple",
    "iphone": "apple",
    "آیفون": "apple",
    "ایفون": "apple",
    "ipad": "apple",
    "آیپد": "apple",
    "xiaomi": "xiaomi",
    "شیائومی": "xiaomi",
    "شیاومی": "xiaomi",
    "redmi": "xiaomi",
    "ردمی": "xiaomi",
    "poco": "xiaomi",
    "پوکو": "xiaomi",
    "anker": "anker",
    "انکر": "anker",
    "baseus": "baseus",
    "بیسوس": "baseus",
    "باسئوس": "baseus",
    "ugreen": "ugreen",
    "یوگرین": "ugreen",
    "asus": "asus",
    "ایسوس": "asus",
    "اسوس": "asus",
    "lenovo": "lenovo",
    "لنوو": "lenovo",
    "huawei": "huawei",
    "هواوی": "huawei",
    "honor": "honor",
    "آنر": "honor",
    "انر": "honor",
    "sony": "sony",
    "سونی": "sony",
    "lg": "lg",
    "ال جی": "lg",
    "philips": "philips",
    "فیلیپس": "philips",
    "nothing": "nothing",
    "ناتینگ": "nothing",
    "motorola": "motorola",
    "موتورولا": "motorola",
    "nokia": "nokia",
    "نوکیا": "nokia",
    "oneplus": "oneplus",
    "وان پلاس": "oneplus",
    "mcdodo": "mcdodo",
    "مک دودو": "mcdodo",
    "ldnio": "ldnio",
    "الدینیو": "ldnio",
}

# Bilingual model-line & tier modifiers normalized into canonical Latin tokens
_MODEL_TOKEN_MAP: dict[str, str] = {
    "آیفون": "iphone",
    "ایفون": "iphone",
    "آیپد": "ipad",
    "ردمی": "redmi",
    "پوکو": "poco",
    "پرو": "pro",
    "مکس": "max",
    "اولترا": "ultra",
    "الترا": "ultra",
    "پلاس": "plus",
    "لایت": "lite",
    "مینی": "mini",
    "نوت": "note",
    "ایر": "air",
    "پد": "pad",
    "نانو": "nano",
    "اف ای": "fe",
}

_KEEP_LATIN_WORDS: frozenset[str] = frozenset(
    {
        "iphone",
        "ipad",
        "macbook",
        "airpods",
        "redmi",
        "poco",
        "pro",
        "max",
        "ultra",
        "plus",
        "lite",
        "mini",
        "note",
        "air",
        "pad",
        "nano",
        "fe",
        "se",
        "neo",
        "gt",
        "fold",
        "flip",
        "edge",
    }
)

# Brand-only tokens stripped after brand identification (sub-lines like iphone/redmi are kept)
_STRIP_AFTER_BRAND: frozenset[str] = frozenset(
    {
        "samsung",
        "سامسونگ",
        "galaxy",
        "گلکسی",
        "apple",
        "اپل",
        "xiaomi",
        "شیائومی",
        "شیاومی",
        "anker",
        "انکر",
        "baseus",
        "بیسوس",
        "باسئوس",
        "ugreen",
        "یوگرین",
        "asus",
        "ایسوس",
        "اسوس",
        "lenovo",
        "لنوو",
        "huawei",
        "هواوی",
        "honor",
        "آنر",
        "انر",
        "sony",
        "سونی",
        "lg",
        "philips",
        "فیلیپس",
        "nothing",
        "ناتینگ",
        "motorola",
        "موتورولا",
        "nokia",
        "نوکیا",
        "oneplus",
    }
)

_NOISE_TOKENS: frozenset[str] = frozenset(
    {
        "گوشی",
        "موبایل",
        "مدل",
        "دو",
        "تک",
        "سیم",
        "کارت",
        "سیمکارت",
        "ظرفیت",
        "حافظه",
        "داخلی",
        "گیگابایت",
        "گیگ",
        "ترابایت",
        "رم",
        "شارژر",
        "دیواری",
        "فندکی",
        "پاوربانک",
        "پاور",
        "بانک",
        "کابل",
        "تایپ",
        "سی",
        "فست",
        "شارژ",
        "سریع",
        "وات",
        "میلی",
        "آمپر",
        "ساعت",
        "اصل",
        "اورجینال",
        "گارانتی",
        "شرکتی",
        "رجیستر",
        "شده",
        "با",
        "به",
        "همراه",
        "و",
        "در",
        "از",
        "برای",
        "نسخه",
        "پک",
        "گلوبال",
        "چین",
        "ویتنام",
        "هند",
        "smartphone",
        "mobile",
        "phone",
        "dual",
        "single",
        "sim",
        "card",
        "ram",
        "rom",
        "storage",
        "memory",
        "gb",
        "tb",
        "mah",
        "watt",
        "watts",
        "charger",
        "wall",
        "adapter",
        "power",
        "bank",
        "powerbank",
        "cable",
        "usb",
        "type",
        "pd",
        "pps",
        "gan",
        "fast",
        "charge",
        "charging",
        "original",
        "global",
        "pack",
        "version",
        "with",
        "and",
        "for",
        "5g",
        "lte",
    }
)

# Pre-compiled spec patterns on normalized text
_SLASH_MEM_RE = re.compile(r"\b(\d{1,4})\s*/\s*(\d{1,4})\s*(?:gb|گیگ|گیگابایت)?\b")
_WARRANTY_SPAN_RE = re.compile(r"\b\d{1,2}\s*(?:ماهه|ماه|ساله|سال|months?|years?)\b")
_RAM_FA_RE = re.compile(r"\b(?:رم|ram)\s*(\d{1,2})\s*(?:gb|گیگ|گیگابایت)?\b")
_RAM_EN_RE = re.compile(r"\b(\d{1,2})\s*(?:gb|گیگ|گیگابایت)\s*(?:رم|ram)\b")
_STORAGE_RE = re.compile(
    r"\b(?:ظرفیت|حافظه(?:\s+داخلی)?|storage|rom)?\s*(\d{1,4})\s*(tb|ترابایت|gb|گیگابایت|گیگ)\b"
)
_STORAGE_BARE_RE = re.compile(
    r"\b(?:ظرفیت|حافظه(?:\s+داخلی)?|storage|rom)\s*(\d{2,4})\b"
)
_COMMON_ROM_GB: frozenset[int] = frozenset({16, 32, 64, 128, 256, 512, 1024, 2048, 4096})
_WATT_RE = re.compile(r"\b(\d{2,3})\s*(?:w|watt|watts|وات)\b")
_MAH_RE = re.compile(r"\b(\d{4,6})\s*(?:mah|میلی\s*آمپر)\b")
_VOL_RE = re.compile(r"\b(\d+(?:\.\d+)?)\s*(ml|l|میل|میلی\s*لیتر|لیتر)\b")
_WEIGHT_RE = re.compile(r"\b(\d+(?:\.\d+)?)\s*(kg|g|gr|گرم|کیلوگرم|کیلو)\b")
_PACK_RE = re.compile(
    r"(?:\b(?:pack\s*of|بسته|پک)\s*(\d{1,3})(?:\s*(?:عددی|تایی|pcs?))?\b"
    r"|\b(\d{1,3})\s*(?:-?\s*pack|عددی|تایی)\b)"
)
_SHADE_RE = re.compile(
    r"\b(?:shade|شید|کد\s*رنگ|شماره\s*رنگ|شماره)\s*([a-z0-9]{1,5})\b"
)
_LENGTH_RE = re.compile(r"\b(\d+(?:\.\d+)?)\s*(cm|m|متر|سانتی\s*متر|سانت)\b")
_NET_4G_RE = re.compile(r"\b4g\b")
_TOKEN_SPLIT_RE = re.compile(r"[a-z0-9\u0600-\u06ff]+")
_ALNUM_CODE_RE = re.compile(r"^(?:[a-z]+\d+[a-z0-9]*|\d+[a-z]+[a-z0-9]*)$")


@lru_cache(maxsize=16)
def _merged_brand_aliases(locale: str, overlay_version: int) -> dict[str, str]:
    _ = overlay_version
    merged: dict[str, str] = {}
    for alias, slug in _BRAND_ALIASES.items():
        key = normalize_text(alias)
        if key:
            merged[key] = slug
    try:
        pack = load_locale(locale)
    except Exception:  # safe fallback if custom locale is absent
        pack = None
    if pack is not None and pack.brand_aliases:
        for alias, slug in pack.brand_aliases.items():
            key = normalize_text(alias)
            if key and key not in merged:
                merged[key] = slug.strip().lower()
    return merged


@lru_cache(maxsize=16)
def _brand_automaton(locale: str, overlay_version: int) -> ahocorasick.Automaton:
    auto = ahocorasick.Automaton()
    for key, slug in _merged_brand_aliases(locale, overlay_version).items():
        auto.add_word(key, (key, slug))
    auto.make_automaton()
    return auto


class EntitySignature(BaseModel):
    """Deterministic canonical identity extracted from a product title without LLM."""

    model_config = ConfigDict(strict=True, frozen=True)

    category: str
    brand: str
    model_key: str
    specs_key: str
    canonical_fingerprint: str
    has_explicit_model: bool
    gtin: str | None = None
    mpn: str | None = None
    extracted_specs: dict[str, str] = Field(default_factory=dict)


class EntityMatchResult(BaseModel):
    """Outcome of matching/registering a crawled product offer against canonical index."""

    model_config = ConfigDict(strict=True, frozen=True)

    canonical_fingerprint: str
    matched_existing: bool
    match_strategy: str
    signature: EntitySignature
    match_confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    needs_llm_review: bool = False
    veto_reason: str | None = None


class EntityPairVerdict(BaseModel):
    """Deterministic pairwise entity resolution verdict with Hard Spec Veto."""

    model_config = ConfigDict(strict=True, frozen=True)

    decision: Literal["match", "ambiguous", "reject"]
    confidence: float = Field(ge=0.0, le=1.0)
    needs_llm_review: bool
    veto_reason: str | None = None
    match_strategy: str


def _detect_brand(norm_title: str, brand_hint: str | None, locale: str = "fa") -> str:
    ov = get_locale_overlay_version()
    aliases = _merged_brand_aliases(locale, ov)
    if brand_hint:
        norm_hint = normalize_text(brand_hint)
        if norm_hint in aliases:
            return aliases[norm_hint]
        if norm_hint:
            return re.sub(r"[^a-z0-9\u0600-\u06ff]+", "-", norm_hint).strip("-") or "unknown"

    best_slug = "unknown"
    best_pos = 10**9
    for end_idx, (matched_key, slug) in _brand_automaton(locale, ov).iter(norm_title):
        start_idx = end_idx - len(matched_key) + 1
        end_excl = end_idx + 1
        left_ok = start_idx == 0 or not norm_title[start_idx - 1].isalnum()
        right_ok = end_excl == len(norm_title) or not norm_title[end_excl].isalnum()
        if left_ok and right_ok and start_idx < best_pos:
            best_pos = start_idx
            best_slug = slug
    return best_slug


def _extract_specs_and_mask(norm_title: str) -> tuple[str, str, dict[str, str]]:
    """Extract canonical variant specs (RAM, ROM, Wattage, mAh, Vol, Weight, Pack, Shade, Len)."""
    ram_gb: int | None = None
    rom_gb: int | None = None
    watt: int | None = None
    mah: int | None = None
    vol_ml: int | None = None
    weight_g: int | None = None
    pack_count: int | None = None
    shade_code: str | None = None
    length_cm: int | None = None
    is_4g = bool(_NET_4G_RE.search(norm_title))
    spans: list[tuple[int, int]] = []

    for m in _SLASH_MEM_RE.finditer(norm_title):
        a, b = int(m.group(1)), int(m.group(2))
        lo, hi = (a, b) if a <= b else (b, a)
        if 1 <= lo <= 64 and 16 <= hi <= 4096:
            ram_gb = lo
            rom_gb = hi
            spans.append(m.span())
            break

    for rx in (_RAM_FA_RE, _RAM_EN_RE):
        for m in rx.finditer(norm_title):
            val = int(m.group(1))
            if 1 <= val <= 64:
                if ram_gb is None:
                    ram_gb = val
                spans.append(m.span())

    for m in _STORAGE_RE.finditer(norm_title):
        val = int(m.group(1))
        unit = m.group(2)
        gb_val = val * 1024 if unit in {"tb", "ترابایت"} else val
        if gb_val == ram_gb:
            spans.append(m.span())
            continue
        if 16 <= gb_val <= 8192 and rom_gb is None:
            rom_gb = gb_val
            spans.append(m.span())

    for m in _STORAGE_BARE_RE.finditer(norm_title):
        val = int(m.group(1))
        if val in _COMMON_ROM_GB:
            if rom_gb is None and val != ram_gb:
                rom_gb = val
            spans.append(m.span())

    for m in _WATT_RE.finditer(norm_title):
        w = int(m.group(1))
        if 10 <= w <= 500 and watt is None:
            watt = w
            spans.append(m.span())

    for m in _MAH_RE.finditer(norm_title):
        cap = int(m.group(1))
        if 1000 <= cap <= 200000 and mah is None:
            mah = cap
            spans.append(m.span())

    for m in _VOL_RE.finditer(norm_title):
        v_raw = float(m.group(1))
        u_raw = m.group(2)
        ml_val = round(v_raw * 1000.0) if u_raw in {"l", "لیتر"} else round(v_raw)
        if 1 <= ml_val <= 50000 and vol_ml is None:
            vol_ml = ml_val
            spans.append(m.span())

    for m in _WEIGHT_RE.finditer(norm_title):
        w_raw = float(m.group(1))
        u_raw = m.group(2)
        # Never confuse cellular network generations (2g/3g/4g/5g) with gram weight
        if u_raw == "g" and m.group(1) in {"2", "3", "4", "5"}:
            continue
        g_val = round(w_raw * 1000.0) if u_raw in {"kg", "کیلوگرم", "کیلو"} else round(w_raw)
        if 1 <= g_val <= 100000 and weight_g is None:
            weight_g = g_val
            spans.append(m.span())

    for m in _PACK_RE.finditer(norm_title):
        p_str = m.group(1) or m.group(2)
        if p_str:
            p_val = int(p_str)
            if 2 <= p_val <= 500 and pack_count is None:
                pack_count = p_val
                spans.append(m.span())

    for m in _SHADE_RE.finditer(norm_title):
        s_val = m.group(1).lower()
        if s_val and shade_code is None:
            shade_code = s_val
            spans.append(m.span())

    for m in _LENGTH_RE.finditer(norm_title):
        l_raw = float(m.group(1))
        u_raw = m.group(2)
        cm_val = round(l_raw * 100.0) if u_raw in {"m", "متر"} else round(l_raw)
        if 5 <= cm_val <= 10000 and length_cm is None:
            length_cm = cm_val
            spans.append(m.span())

    for m in _WARRANTY_SPAN_RE.finditer(norm_title):
        spans.append(m.span())

    chars = list(norm_title)
    for s, e in spans:
        for i in range(s, e):
            chars[i] = " "
    masked = "".join(chars)

    parts: list[str] = []
    extracted: dict[str, str] = {}
    if ram_gb is not None:
        parts.append(f"ram{ram_gb}gb")
        extracted["ram"] = f"{ram_gb}gb"
    if rom_gb is not None:
        parts.append(f"rom{rom_gb}gb")
        extracted["rom"] = f"{rom_gb}gb"
    if watt is not None:
        parts.append(f"{watt}w")
        extracted["watt"] = f"{watt}w"
    if mah is not None:
        parts.append(f"{mah}mah")
        extracted["mah"] = f"{mah}mah"
    if is_4g:
        parts.append("4g")
        extracted["net"] = "4g"
    if vol_ml is not None:
        parts.append(f"vol{vol_ml}ml")
        extracted["vol"] = f"{vol_ml}ml"
    if weight_g is not None:
        parts.append(f"wt{weight_g}g")
        extracted["wt"] = f"{weight_g}g"
    if pack_count is not None:
        parts.append(f"pack{pack_count}")
        extracted["pack"] = str(pack_count)
    if shade_code is not None:
        parts.append(f"shade{shade_code}")
        extracted["shade"] = shade_code
    if length_cm is not None:
        parts.append(f"len{length_cm}cm")
        extracted["len"] = f"{length_cm}cm"
    return ("-".join(parts) if parts else "base"), masked, extracted


def extract_entity_signature(
    title: str,
    *,
    category: str = "general",
    brand_hint: str | None = None,
    locale: str = "fa",
    gtin: str | None = None,
    mpn: str | None = None,
) -> EntitySignature:
    """Extract deterministic brand, model code, GTIN/MPN, and variant specs in < 0.2 ms."""
    cat = normalize_text(category).replace(" ", "_") or "general"
    norm = normalize_text(title)
    # Normalize multi-word Persian modifier before token split
    norm = norm.replace("اف ای", " fe ").replace("وان پلاس", " oneplus ").replace("ال جی", " lg ")
    brand = _detect_brand(norm, brand_hint, locale=locale)
    specs_key, masked, extracted_specs = _extract_specs_and_mask(norm)

    valid_gtin: str | None = None
    if gtin:
        gtin_res = validate_gtin(gtin)
        if gtin_res.is_valid and gtin_res.normalized_gtin is not None:
            valid_gtin = gtin_res.normalized_gtin

    norm_mpn: str | None = None
    if mpn:
        cleaned_mpn = re.sub(r"[^a-z0-9]+", "", normalize_text(mpn))
        if len(cleaned_mpn) >= 3:
            norm_mpn = cleaned_mpn

    model_tokens: list[str] = []
    has_explicit = bool(valid_gtin or norm_mpn)
    raw_tokens = _TOKEN_SPLIT_RE.findall(masked)
    for tok in raw_tokens:
        mapped = _MODEL_TOKEN_MAP.get(tok, tok)
        if mapped in _STRIP_AFTER_BRAND or mapped in _NOISE_TOKENS or mapped == "4g":
            continue
        if _ALNUM_CODE_RE.match(mapped):
            has_explicit = True
            if mapped not in model_tokens:
                model_tokens.append(mapped)
        elif mapped in _KEEP_LATIN_WORDS:
            if mapped not in model_tokens:
                model_tokens.append(mapped)
        elif mapped.isdigit() and 1 <= len(mapped) <= 4:
            has_explicit = True
            if mapped not in model_tokens:
                model_tokens.append(mapped)

    if model_tokens:
        model_key = "-".join(sorted(model_tokens[:6]))
    else:
        # Fallback compact digest of remaining descriptive tokens
        rem = [
            t
            for t in raw_tokens
            if t not in _STRIP_AFTER_BRAND and t not in _NOISE_TOKENS and len(t) > 1
        ]
        basis = " ".join(sorted(set(rem))) or norm
        model_key = "txt-" + hashlib.blake2b(basis.encode("utf-8"), digest_size=5).hexdigest()

    if valid_gtin is not None:
        fp = f"gtin:{valid_gtin}"
    elif norm_mpn is not None and brand != "unknown":
        fp = f"mpn:{brand}:{norm_mpn}:{specs_key}"
    else:
        fp = f"{cat}:{brand}:{model_key}:{specs_key}"

    return EntitySignature(
        category=cat,
        brand=brand,
        model_key=model_key,
        specs_key=specs_key,
        canonical_fingerprint=fp,
        has_explicit_model=has_explicit,
        gtin=valid_gtin,
        mpn=norm_mpn,
        extracted_specs=extracted_specs,
    )


def _dice_bigram_similarity(a: str, b: str) -> float:
    if a == b:
        return 1.0
    if len(a) < 2 or len(b) < 2:
        return 0.0
    bg_a = {a[i : i + 2] for i in range(len(a) - 1)}
    bg_b = {b[i : i + 2] for i in range(len(b) - 1)}
    return (2.0 * len(bg_a & bg_b)) / (len(bg_a) + len(bg_b))


def compare_entities(sig_a: EntitySignature, sig_b: EntitySignature) -> EntityPairVerdict:
    """Compare two EntitySignatures with Hard Spec Veto and borderline LLM routing."""
    # Stage 1: Exact GTIN blocking
    if sig_a.gtin and sig_b.gtin:
        if sig_a.gtin == sig_b.gtin:
            return EntityPairVerdict(
                decision="match",
                confidence=1.0,
                needs_llm_review=False,
                match_strategy="exact_gtin",
            )
        return EntityPairVerdict(
            decision="reject",
            confidence=0.0,
            needs_llm_review=False,
            veto_reason="gtin_conflict",
            match_strategy="gtin_veto",
        )

    # Stage 2: Hard Spec Veto (never merge conflicting volume, weight, pack, shade, storage, etc.)
    shared_keys = set(sig_a.extracted_specs) & set(sig_b.extracted_specs)
    for key in sorted(shared_keys):
        if sig_a.extracted_specs[key] != sig_b.extracted_specs[key]:
            return EntityPairVerdict(
                decision="reject",
                confidence=0.0,
                needs_llm_review=False,
                veto_reason=f"spec_conflict:{key}",
                match_strategy="hard_spec_veto",
            )

    # Brand conflict veto when both brands are explicitly known
    if sig_a.brand != "unknown" and sig_b.brand != "unknown" and sig_a.brand != sig_b.brand:
        return EntityPairVerdict(
            decision="reject",
            confidence=0.0,
            needs_llm_review=False,
            veto_reason="brand_conflict",
            match_strategy="brand_veto",
        )

    # Exact canonical fingerprint or MPN match
    if sig_a.canonical_fingerprint == sig_b.canonical_fingerprint:
        return EntityPairVerdict(
            decision="match",
            confidence=0.98,
            needs_llm_review=False,
            match_strategy="exact_signature",
        )

    if sig_a.mpn and sig_b.mpn and sig_a.mpn == sig_b.mpn:
        return EntityPairVerdict(
            decision="match",
            confidence=0.96,
            needs_llm_review=False,
            match_strategy="exact_mpn",
        )

    # Stage 3: Deterministic token + overlap + bigram similarity for borderline routing
    tok_a = set(sig_a.model_key.split("-"))
    tok_b = set(sig_b.model_key.split("-"))
    inter = len(tok_a & tok_b)
    jaccard = inter / max(1, len(tok_a | tok_b))
    overlap = inter / max(1, min(len(tok_a), len(tok_b)))
    dice = _dice_bigram_similarity(sig_a.model_key, sig_b.model_key)
    score = round(0.45 * jaccard + 0.35 * overlap + 0.20 * dice, 4)

    if score >= 0.88:
        return EntityPairVerdict(
            decision="match",
            confidence=score,
            needs_llm_review=False,
            match_strategy="high_similarity",
        )
    if score >= 0.60:
        return EntityPairVerdict(
            decision="ambiguous",
            confidence=score,
            needs_llm_review=True,
            match_strategy="borderline_llm_route",
        )
    return EntityPairVerdict(
        decision="reject",
        confidence=score,
        needs_llm_review=False,
        veto_reason="low_model_similarity",
        match_strategy="similarity_reject",
    )


class CanonicalEntityMatcher:
    """Fast O(1) exact model-code + bucketed MinHashLSH cross-site entity resolver."""

    def __init__(self, *, lsh_threshold: float = 0.72, num_perm: int = 32) -> None:
        self._lsh_threshold = lsh_threshold
        self._num_perm = num_perm
        base_mh = MinHash(num_perm=num_perm)
        self._perms: object = base_mh.permutations
        self._scheme: str = str(base_mh.scheme)
        init_lsh = MinHashLSH(threshold=lsh_threshold, num_perm=num_perm)
        self._lsh_params: tuple[int, int] = (int(init_lsh.b), int(init_lsh.r))
        self._exact_fps: set[str] = set()
        self._buckets: dict[str, MinHashLSH] = {}

    def _build_minhash(self, norm_title: str) -> MinHash:
        tokens = [
            _MODEL_TOKEN_MAP.get(t, t)
            for t in _TOKEN_SPLIT_RE.findall(norm_title)
            if t not in _NOISE_TOKENS and len(t) > 1
        ]
        if not tokens:
            tokens = [norm_title or "_"]
        mh = MinHash(num_perm=self._num_perm, permutations=self._perms, scheme=self._scheme)
        mh.update_batch([t.encode("utf-8") for t in tokens])
        return mh

    def match_or_register(
        self,
        title: str,
        *,
        category: str = "general",
        brand_hint: str | None = None,
        locale: str = "fa",
        gtin: str | None = None,
        mpn: str | None = None,
    ) -> EntityMatchResult:
        """Resolve a crawled product title to an existing or new canonical_fingerprint."""
        sig = extract_entity_signature(
            title,
            category=category,
            brand_hint=brand_hint,
            locale=locale,
            gtin=gtin,
            mpn=mpn,
        )
        fp = sig.canonical_fingerprint
        if fp in self._exact_fps:
            strategy = "exact_gtin" if sig.gtin else "exact_signature"
            return EntityMatchResult(
                canonical_fingerprint=fp,
                matched_existing=True,
                match_strategy=strategy,
                signature=sig,
                match_confidence=1.0 if sig.gtin else 0.98,
                needs_llm_review=False,
            )

        # Bucket LSH strictly by (category, brand, specs_key) to prevent cross-variant merges
        bucket_key = f"{sig.category}:{sig.brand}:{sig.specs_key}"
        if not sig.has_explicit_model:
            mh = self._build_minhash(normalize_text(title))
            lsh = self._buckets.get(bucket_key)
            if lsh is not None:
                hits = lsh.query(mh)
                if hits:
                    matched_fp = str(hits[0])
                    return EntityMatchResult(
                        canonical_fingerprint=matched_fp,
                        matched_existing=True,
                        match_strategy="bucketed_minhash_lsh",
                        signature=sig,
                    )
            else:
                lsh = MinHashLSH(
                    threshold=self._lsh_threshold,
                    num_perm=self._num_perm,
                    params=self._lsh_params,
                )
                self._buckets[bucket_key] = lsh
            lsh.insert(fp, mh)

        self._exact_fps.add(fp)
        return EntityMatchResult(
            canonical_fingerprint=fp,
            matched_existing=False,
            match_strategy="registered_new",
            signature=sig,
        )
