"""Deterministic, zero-LLM cross-site Product Entity Matcher (< 0.5 ms per item)."""

from __future__ import annotations

import hashlib
import re
from functools import lru_cache

import ahocorasick
from datasketch import MinHash, MinHashLSH
from pydantic import BaseModel, ConfigDict

from bazaar_radar.normalizer.engine import normalize_text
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


class EntityMatchResult(BaseModel):
    """Outcome of matching/registering a crawled product offer against canonical index."""

    model_config = ConfigDict(strict=True, frozen=True)

    canonical_fingerprint: str
    matched_existing: bool
    match_strategy: str
    signature: EntitySignature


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


def _extract_specs_and_mask(norm_title: str) -> tuple[str, str]:
    """Extract canonical variant specs (RAM, ROM, Wattage, mAh, 4G) and mask their spans."""
    ram_gb: int | None = None
    rom_gb: int | None = None
    watt: int | None = None
    mah: int | None = None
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

    for m in _WARRANTY_SPAN_RE.finditer(norm_title):
        spans.append(m.span())

    chars = list(norm_title)
    for s, e in spans:
        for i in range(s, e):
            chars[i] = " "
    masked = "".join(chars)

    parts: list[str] = []
    if ram_gb is not None:
        parts.append(f"ram{ram_gb}gb")
    if rom_gb is not None:
        parts.append(f"rom{rom_gb}gb")
    if watt is not None:
        parts.append(f"{watt}w")
    if mah is not None:
        parts.append(f"{mah}mah")
    if is_4g:
        parts.append("4g")
    return ("-".join(parts) if parts else "base"), masked


def extract_entity_signature(
    title: str,
    *,
    category: str = "general",
    brand_hint: str | None = None,
    locale: str = "fa",
) -> EntitySignature:
    """Extract deterministic brand, model code, and variant specs in < 0.2 ms (zero LLM)."""
    cat = normalize_text(category).replace(" ", "_") or "general"
    norm = normalize_text(title)
    # Normalize multi-word Persian modifier before token split
    norm = norm.replace("اف ای", " fe ").replace("وان پلاس", " oneplus ").replace("ال جی", " lg ")
    brand = _detect_brand(norm, brand_hint, locale=locale)
    specs_key, masked = _extract_specs_and_mask(norm)

    model_tokens: list[str] = []
    has_explicit = False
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

    fp = f"{cat}:{brand}:{model_key}:{specs_key}"
    return EntitySignature(
        category=cat,
        brand=brand,
        model_key=model_key,
        specs_key=specs_key,
        canonical_fingerprint=fp,
        has_explicit_model=has_explicit,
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
    ) -> EntityMatchResult:
        """Resolve a crawled product title to an existing or new canonical_fingerprint."""
        sig = extract_entity_signature(
            title, category=category, brand_hint=brand_hint, locale=locale
        )
        fp = sig.canonical_fingerprint
        if fp in self._exact_fps:
            return EntityMatchResult(
                canonical_fingerprint=fp,
                matched_existing=True,
                match_strategy="exact_signature",
                signature=sig,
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
