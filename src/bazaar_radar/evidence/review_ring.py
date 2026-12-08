"""NetworkX behavioral burst & template-clique fake review ring detector."""

from __future__ import annotations

import math
from collections import defaultdict
from datetime import datetime

import networkx as nx
from pydantic import BaseModel, ConfigDict, Field

from bazaar_radar.normalizer.engine import normalize_text


class ReviewInput(BaseModel):
    """Single product/seller review for ring and burst analysis."""

    model_config = ConfigDict(strict=True, frozen=True)

    review_id: str = Field(min_length=1)
    reviewer_id: str = Field(min_length=1)
    target_id: str = Field(min_length=1)
    rating: int = Field(ge=1, le=5)
    text: str
    created_at: datetime


class ReviewRingReport(BaseModel):
    """Deterministic fake review ring analysis output."""

    model_config = ConfigDict(strict=True, frozen=True)

    total_reviews: int
    burst_z_score: float
    burst_flagged: bool
    template_clique_review_ids: list[str]
    suspicious_reviewer_ids: list[str]
    ring_risk_score: float = Field(ge=0.0, le=1.0)


def _token_set(text: str) -> set[str]:
    return set(normalize_text(text).split())


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 1.0
    union = a | b
    return len(a & b) / len(union) if union else 0.0


class ReviewRingDetector:
    """Detects 24h 5-star burst anomalies (z > 3.0) and template cliques (Jaccard >= 0.75)."""

    def __init__(
        self,
        *,
        burst_z_threshold: float = 3.0,
        template_jaccard_threshold: float = 0.75,
        min_clique_size: int = 3,
    ) -> None:
        self._burst_z_threshold = burst_z_threshold
        self._jaccard_threshold = template_jaccard_threshold
        self._min_clique_size = min_clique_size

    def analyze(self, reviews: list[ReviewInput]) -> ReviewRingReport:
        """Analyze reviews using a bipartite reviewer-target graph and 24h burst statistics."""
        if not reviews:
            return ReviewRingReport(
                total_reviews=0,
                burst_z_score=0.0,
                burst_flagged=False,
                template_clique_review_ids=[],
                suspicious_reviewer_ids=[],
                ring_risk_score=0.0,
            )

        # 1. Build bipartite graph: reviewer <-> target
        bipartite: nx.Graph[str] = nx.Graph()
        for rev in reviews:
            bipartite.add_node(f"r:{rev.reviewer_id}", bipartite=0)
            bipartite.add_node(f"t:{rev.target_id}", bipartite=1)
            bipartite.add_edge(f"r:{rev.reviewer_id}", f"t:{rev.target_id}", rating=rev.rating)

        # 2. 24-hour 5-star burst z-score across daily buckets
        daily_five_star: dict[str, int] = defaultdict(int)
        all_days: set[str] = set()
        for rev in reviews:
            day_key = rev.created_at.strftime("%Y-%m-%d")
            all_days.add(day_key)
            if rev.rating == 5:
                daily_five_star[day_key] += 1

        counts = [daily_five_star.get(day, 0) for day in sorted(all_days)]
        burst_z = 0.0
        if len(counts) >= 3:
            mean = sum(counts) / len(counts)
            variance = sum((c - mean) ** 2 for c in counts) / len(counts)
            std = math.sqrt(variance)
            if std > 0:
                burst_z = (max(counts) - mean) / std
        burst_flagged = burst_z > self._burst_z_threshold

        # 3. Template similarity graph (Jaccard >= threshold) -> connected cliques
        sim_graph: nx.Graph[str] = nx.Graph()
        token_sets = [_token_set(r.text) for r in reviews]
        for rev in reviews:
            sim_graph.add_node(rev.review_id, reviewer_id=rev.reviewer_id)

        n = len(reviews)
        for i in range(n):
            if len(token_sets[i]) < 2:
                continue
            for j in range(i + 1, n):
                if len(token_sets[j]) < 2:
                    continue
                if _jaccard(token_sets[i], token_sets[j]) >= self._jaccard_threshold:
                    sim_graph.add_edge(reviews[i].review_id, reviews[j].review_id)

        clique_review_ids: set[str] = set()
        suspicious_reviewers: set[str] = set()
        for component in nx.connected_components(sim_graph):
            if len(component) >= self._min_clique_size:
                clique_review_ids.update(str(rid) for rid in component)
                for rid in component:
                    suspicious_reviewers.add(str(sim_graph.nodes[rid]["reviewer_id"]))

        # Also flag reviewers sharing >= 2 identical targets in high-density clusters
        for node in bipartite.nodes:
            if str(node).startswith("r:") and bipartite.degree(node) >= 3:
                neighbors = list(bipartite.neighbors(node))
                if all(bipartite[node][nb].get("rating") == 5 for nb in neighbors):
                    suspicious_reviewers.add(str(node)[2:])

        clique_ratio = len(clique_review_ids) / len(reviews)
        risk = min(
            1.0,
            (0.5 if burst_flagged else 0.0) + min(0.5, clique_ratio * 1.2),
        )

        return ReviewRingReport(
            total_reviews=len(reviews),
            burst_z_score=round(burst_z, 4),
            burst_flagged=burst_flagged,
            template_clique_review_ids=sorted(clique_review_ids),
            suspicious_reviewer_ids=sorted(suspicious_reviewers),
            ring_risk_score=round(risk, 4),
        )
