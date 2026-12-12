"""Zero-dependency pure-Python BM25 markdown pruner preserving structured headers & tables."""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Sequence

from bazaar_radar.normalizer.engine import normalize_text

_TOKEN_RE = re.compile(r"[a-z0-9\u0600-\u06ff]{2,}")
_PINNED_HEADER = "[Structured Product Data]"


def _tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(normalize_text(text))


def bm25_prune_markdown(
    text: str,
    query: str,
    *,
    extra_terms: Sequence[str] = (),
    max_chars: int = 4500,
    k1: float = 1.5,
    b: float = 0.75,
) -> str:
    """Prune noisy page Markdown to `max_chars` in <0.5ms while keeping tables & pinned headers."""
    cleaned = text.strip()
    if len(cleaned) <= max_chars or max_chars <= 0:
        return cleaned

    pinned = ""
    body = cleaned
    if cleaned.startswith(_PINNED_HEADER):
        split_pos = cleaned.find("\n\n")
        if split_pos != -1 and split_pos < max_chars:
            pinned = cleaned[:split_pos].strip()
            body = cleaned[split_pos + 2 :].strip()

    budget = max_chars - (len(pinned) + 2 if pinned else 0)
    if budget <= 0:
        return pinned[:max_chars]

    raw_blocks = [blk.strip() for blk in re.split(r"\n{2,}", body) if blk.strip()]
    if not raw_blocks:
        return pinned or cleaned[:max_chars]

    query_tokens = list(dict.fromkeys(_tokenize(query) + _tokenize(" ".join(extra_terms))))
    if not query_tokens:
        out = "\n\n".join(raw_blocks)[:budget].strip()
        return f"{pinned}\n\n{out}".strip() if pinned else out

    doc_tokens = [_tokenize(blk) for blk in raw_blocks]
    n_docs = len(raw_blocks)
    avgdl = max(1.0, sum(len(toks) for toks in doc_tokens) / n_docs)

    df: Counter[str] = Counter()
    for toks in doc_tokens:
        for uniq in set(toks):
            df[uniq] += 1

    idf = {
        term: math.log(1.0 + (n_docs - df[term] + 0.5) / (df[term] + 0.5))
        for term in query_tokens
    }

    scored: list[tuple[float, int]] = []
    for idx, (blk, toks) in enumerate(zip(raw_blocks, doc_tokens, strict=True)):
        tf = Counter(toks)
        dl = len(toks)
        denom_norm = k1 * (1.0 - b + b * (dl / avgdl))
        score = 0.0
        for term in query_tokens:
            freq = tf.get(term, 0)
            if freq:
                score += idf[term] * (freq * (k1 + 1.0)) / (freq + denom_norm)
        # Preserve lead summary context and technical specification tables
        if idx == 0:
            score += 0.45
        elif idx == 1:
            score += 0.20
        if "|" in blk and "\n|" in blk:
            score += 0.65
        scored.append((score, idx))

    scored.sort(key=lambda item: (-item[0], item[1]))
    chosen_indices: list[int] = []
    used = 0
    for _, idx in scored:
        blk_len = len(raw_blocks[idx]) + (2 if chosen_indices else 0)
        if used + blk_len <= budget:
            chosen_indices.append(idx)
            used += blk_len
        elif not chosen_indices:
            # First best block alone exceeds budget: slice cleanly
            sliced = raw_blocks[idx][:budget].strip()
            return f"{pinned}\n\n{sliced}".strip() if pinned else sliced

    chosen_indices.sort()
    pruned_body = "\n\n".join(raw_blocks[i] for i in chosen_indices)
    return f"{pinned}\n\n{pruned_body}".strip() if pinned else pruned_body
