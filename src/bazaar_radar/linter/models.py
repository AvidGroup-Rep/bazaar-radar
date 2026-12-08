"""Strict Pydantic v2 DTOs for the Merchant Feed Linter."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

IssueSeverity = Literal["error", "warning", "info"]


class FeedItemInput(BaseModel):
    """Single merchant catalog feed item to lint."""

    model_config = ConfigDict(strict=True, frozen=True)

    item_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    category: str = Field(min_length=1)
    price: int | float | str
    currency: str | None = None
    in_stock: bool = True
    attributes: dict[str, Any] = Field(default_factory=dict)
    url: str | None = None
    observed_at: datetime | None = None


class LintIssue(BaseModel):
    """Single actionable merchant feed lint finding."""

    model_config = ConfigDict(strict=True, frozen=True)

    item_id: str
    code: str
    severity: IssueSeverity
    message: str
    field: str | None = None


class LintReport(BaseModel):
    """Aggregated merchant feed lint report."""

    model_config = ConfigDict(strict=True, frozen=True)

    locale: str
    total_items: int
    error_count: int
    warning_count: int
    passed: bool
    issues: list[LintIssue]
