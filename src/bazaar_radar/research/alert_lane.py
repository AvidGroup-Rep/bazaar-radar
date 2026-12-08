"""Low-engagement / high-severity alert lane classifier for consumer safety & defects."""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from bazaar_radar.normalizer.engine import normalize_text
from bazaar_radar.normalizer.locale_loader import load_locale


class AlertItem(BaseModel):
    """High-severity consumer warning preserved even when engagement is low."""

    model_config = ConfigDict(strict=True, frozen=True)

    doc_id: str
    title: str
    source_uri: str | None = None
    matched_signals: list[str]
    severity_score: float = Field(ge=0.0, le=1.0)
    engagement_count: int = Field(ge=0)


class AlertLaneClassifier:
    """Identifies high-severity defect/safety/fraud reports using locale caveat signals."""

    def __init__(self, locale: str = "en", *, locales_dir: Path | None = None) -> None:
        pack = load_locale(locale, locales_dir)
        self._caveat_signals = [normalize_text(c) for c in pack.slop_patterns["caveat_signals"]]

    def classify(
        self,
        *,
        doc_id: str,
        title: str,
        text: str,
        engagement_count: int = 0,
        source_uri: str | None = None,
    ) -> AlertItem | None:
        """Return an AlertItem if the text contains high-severity caveat signals."""
        combined = normalize_text(f"{title} {text}")
        matched = [sig for sig in self._caveat_signals if sig and sig in combined]
        if not matched:
            return None

        # Low-engagement high-severity reports get boosted so they aren't drowned by viral slop
        base_severity = min(1.0, 0.35 + 0.25 * len(matched))
        low_engagement_boost = 0.15 if engagement_count < 10 else 0.0
        severity = min(1.0, base_severity + low_engagement_boost)

        return AlertItem(
            doc_id=doc_id,
            title=title,
            source_uri=source_uri,
            matched_signals=matched,
            severity_score=round(severity, 4),
            engagement_count=max(0, engagement_count),
        )
