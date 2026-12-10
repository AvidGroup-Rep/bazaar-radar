"""AI & Search crawler robots.txt governance auditor (< 0.1 ms)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

BotRole = Literal["search_shopping", "training_only"]

# Distinguishes discovery/shopping crawlers from model-training-only crawlers (2026)
TRACKED_BOTS: tuple[tuple[str, BotRole], ...] = (
    ("Googlebot", "search_shopping"),
    ("OAI-SearchBot", "search_shopping"),
    ("ChatGPT-User", "search_shopping"),
    ("PerplexityBot", "search_shopping"),
    ("Claude-SearchBot", "search_shopping"),
    ("Amazonbot", "search_shopping"),
    ("GPTBot", "training_only"),
    ("Google-Extended", "training_only"),
    ("ClaudeBot", "training_only"),
    ("Applebot-Extended", "training_only"),
    ("CCBot", "training_only"),
)


class CrawlerAccessStatus(BaseModel):
    """Effective root-path access status for a single search or AI crawler."""

    model_config = ConfigDict(strict=True, frozen=True)

    bot_name: str
    role: BotRole
    allowed: bool
    matched_rule: str


class CrawlerGovernanceReport(BaseModel):
    """Aggregated robots.txt governance audit separating shopping search from training bots."""

    model_config = ConfigDict(strict=True, frozen=True)

    statuses: list[CrawlerAccessStatus]
    blocked_search_bots: list[str] = Field(default_factory=list)
    allowed_training_bots: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


def _parse_robots_groups(robots_txt: str) -> dict[str, list[tuple[str, str]]]:
    """Parse robots.txt into lowercased user-agent -> [(directive, path), ...]."""
    groups: dict[str, list[tuple[str, str]]] = {}
    current_agents: list[str] = []
    seen_rule_in_block = False

    for raw_line in robots_txt.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key_raw, val_raw = line.split(":", 1)
        key = key_raw.strip().lower()
        val = val_raw.strip()
        if key == "user-agent":
            if seen_rule_in_block:
                current_agents = []
                seen_rule_in_block = False
            agent = val.lower()
            if agent:
                current_agents.append(agent)
                groups.setdefault(agent, [])
        elif key in {"allow", "disallow"} and current_agents:
            seen_rule_in_block = True
            for agent in current_agents:
                groups[agent].append((key, val))
    return groups


def _eval_path_access(rules: list[tuple[str, str]], path: str) -> tuple[bool, str]:
    """RFC 9309 longest-match Allow/Disallow evaluation for a target path."""
    best_len = -1
    best_allow = True
    best_rule = "default:allow"

    for directive, pattern in rules:
        if pattern == "":
            # Empty Disallow means allow all
            if directive == "disallow" and best_len < 0:
                best_allow = True
                best_rule = "Disallow: (empty)"
            continue
        prefix = pattern.rstrip("*")
        # Tie-breaker per RFC 9309: Allow wins over Disallow on equal length
        if (
            path.startswith(prefix)
            and len(prefix) >= best_len
            and (len(prefix) > best_len or directive == "allow")
        ):
            best_len = len(prefix)
            best_allow = directive == "allow"
            best_rule = f"{directive.capitalize()}: {pattern}"
    return best_allow, best_rule


def audit_robots_txt(
    robots_txt: str,
    *,
    target_path: str = "/",
) -> CrawlerGovernanceReport:
    """Audit robots.txt for 2026 search/shopping vs. training-only AI bots (< 0.1 ms)."""
    groups = _parse_robots_groups(robots_txt)
    wildcard_rules = groups.get("*", [])

    statuses: list[CrawlerAccessStatus] = []
    blocked_search: list[str] = []
    allowed_training: list[str] = []
    warnings: list[str] = []

    for bot_name, role in TRACKED_BOTS:
        bot_rules = groups.get(bot_name.lower())
        effective_rules = bot_rules if bot_rules is not None else wildcard_rules
        allowed, matched = _eval_path_access(effective_rules, target_path)
        statuses.append(
            CrawlerAccessStatus(
                bot_name=bot_name,
                role=role,
                allowed=allowed,
                matched_rule=matched,
            )
        )
        if role == "search_shopping" and not allowed:
            blocked_search.append(bot_name)
        elif role == "training_only" and allowed:
            allowed_training.append(bot_name)

    if blocked_search:
        warnings.append(
            "AI/search shopping discovery bots are blocked: "
            + ", ".join(blocked_search)
            + " (may remove products from AI Overviews, ChatGPT Shopping, or Perplexity)."
        )
    if "GPTBot" not in blocked_search and "OAI-SearchBot" in blocked_search:
        warnings.append(
            "OAI-SearchBot (ChatGPT search discovery) is blocked — consider allowing "
            "OAI-SearchBot while blocking GPTBot if you only want to opt out of model training."
        )

    return CrawlerGovernanceReport(
        statuses=statuses,
        blocked_search_bots=blocked_search,
        allowed_training_bots=allowed_training,
        warnings=warnings,
    )


def recommend_robots_policy(
    *,
    policy: Literal["allow_shopping_block_training", "allow_all"] = "allow_shopping_block_training",
    sitemap_url: str | None = None,
) -> str:
    """Generate a clean robots.txt snippet for ecommerce AI-search governance."""
    lines: list[str] = ["# Bazaar Radar recommended ecommerce AI crawler policy"]
    if policy == "allow_shopping_block_training":
        for bot, role in TRACKED_BOTS:
            if role == "search_shopping":
                lines.extend([f"User-agent: {bot}", "Allow: /", ""])
        for bot, role in TRACKED_BOTS:
            if role == "training_only":
                lines.extend([f"User-agent: {bot}", "Disallow: /", ""])
    else:
        lines.extend(["User-agent: *", "Allow: /", ""])
    if sitemap_url:
        lines.append(f"Sitemap: {sitemap_url}")
    return "\n".join(lines).strip() + "\n"
