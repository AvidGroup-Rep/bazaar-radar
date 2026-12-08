"""Parallel multi-source 30-day market research collector, deduplicator, and alert merger."""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field

from bazaar_radar.evidence.anti_slop import AntiSlopEngine, DocumentInput
from bazaar_radar.ports.source_port import ISourceProvider
from bazaar_radar.research.alert_lane import AlertItem, AlertLaneClassifier


class ResearchItem(BaseModel):
    """Deduplicated, anti-slop scored market research item."""

    model_config = ConfigDict(strict=True, frozen=True)

    doc_id: str
    title: str
    text: str
    source_uri: str | None = None
    provider_id: str
    published_at: datetime
    simhash_64: str
    cluster_id: int
    weight: float = Field(ge=0.0, le=1.0)
    is_slop: bool
    is_duplicate: bool


class ResearchSummary(BaseModel):
    """Aggregated 30-day research output with anti-slop metrics and high-severity alerts."""

    model_config = ConfigDict(strict=True, frozen=True)

    query: str
    locale: str
    window_days: int
    total_fetched: int
    unique_clusters: int
    slop_count: int
    items: list[ResearchItem]
    alerts: list[AlertItem]
    provider_errors: dict[str, str]


def _parse_iso(raw: Any) -> datetime:
    if isinstance(raw, datetime):
        return raw if raw.tzinfo is not None else raw.replace(tzinfo=UTC)
    if isinstance(raw, str):
        try:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)
        except ValueError:
            pass
    return datetime.now(UTC)


class ResearchOrchestrator:
    """Runs ISourceProviders concurrently, filters to window_days, scores anti-slop & alerts."""

    def __init__(
        self,
        providers: Sequence[ISourceProvider],
        *,
        locales_dir: Path | None = None,
    ) -> None:
        self._providers = list(providers)
        self._locales_dir = locales_dir

    async def research(
        self,
        query: str,
        locale: str = "en",
        *,
        window_days: int = 30,
        limit_per_provider: int = 15,
        now: datetime | None = None,
    ) -> ResearchSummary:
        check_now = now or datetime.now(UTC)
        cutoff = check_now - timedelta(days=window_days)

        eligible = [p for p in self._providers if locale in p.supported_locales]
        tasks = [
            p.fetch_recent(
                query=query,
                locale=locale,
                window_days=window_days,
                limit=limit_per_provider,
            )
            for p in eligible
        ]
        raw_results = await asyncio.gather(*tasks, return_exceptions=True)

        merged: list[dict[str, Any]] = []
        provider_errors: dict[str, str] = {}
        for provider, result in zip(eligible, raw_results, strict=True):
            if isinstance(result, BaseException):
                provider_errors[provider.provider_id] = f"{type(result).__name__}: {result}"
                continue
            for item in result:
                pub_dt = _parse_iso(item.get("published_at"))
                if pub_dt >= cutoff:
                    merged.append(
                        {**item, "_parsed_dt": pub_dt, "_provider_id": provider.provider_id}
                    )

        anti_slop = AntiSlopEngine(locale=locale, locales_dir=self._locales_dir)
        alert_classifier = AlertLaneClassifier(locale=locale, locales_dir=self._locales_dir)

        doc_inputs = [
            DocumentInput(
                doc_id=str(row.get("doc_id", f"doc-{idx}")),
                text=str(row.get("text", "")),
                domain=urlparse(str(row.get("source_uri", ""))).netloc,
            )
            for idx, row in enumerate(merged)
        ]
        cluster_res = anti_slop.deduplicate_and_score(doc_inputs)

        items: list[ResearchItem] = []
        alerts: list[AlertItem] = []
        for row, scored in zip(merged, cluster_res.documents, strict=True):
            source_uri = str(row["source_uri"]) if row.get("source_uri") else None
            title = str(row.get("title", ""))
            text = str(row.get("text", ""))
            items.append(
                ResearchItem(
                    doc_id=scored.doc_id,
                    title=title,
                    text=text,
                    source_uri=source_uri,
                    provider_id=str(row["_provider_id"]),
                    published_at=row["_parsed_dt"],
                    simhash_64=scored.simhash_64,
                    cluster_id=scored.cluster_id,
                    weight=scored.weight,
                    is_slop=scored.is_slop,
                    is_duplicate=scored.is_duplicate,
                )
            )
            if not scored.is_duplicate:
                alert = alert_classifier.classify(
                    doc_id=scored.doc_id,
                    title=title,
                    text=text,
                    engagement_count=int(row.get("engagement_count", 0)),
                    source_uri=source_uri,
                )
                if alert is not None:
                    alerts.append(alert)

        return ResearchSummary(
            query=query,
            locale=locale,
            window_days=window_days,
            total_fetched=len(merged),
            unique_clusters=cluster_res.unique_clusters,
            slop_count=cluster_res.slop_count,
            items=items,
            alerts=alerts,
            provider_errors=provider_errors,
        )
