"""Structured RFC 9457 ProblemDetails error types with actionable next steps."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class ProblemDetails(BaseModel):
    """RFC 9457 Problem Details response with an actionable next_step."""

    model_config = ConfigDict(strict=True, frozen=True)

    type: str = Field(min_length=1)
    title: str = Field(min_length=1)
    status: int = Field(ge=400, le=599)
    detail: str = Field(min_length=1)
    next_step: str = Field(min_length=1)


class BazaarRadarError(Exception):
    """Base exception carrying a structured RFC 9457 ProblemDetails payload."""

    def __init__(self, problem: ProblemDetails) -> None:
        self.problem = problem
        super().__init__(f"[{problem.status}] {problem.title}: {problem.detail}")


def make_problem(
    *,
    error_code: str,
    title: str,
    status: int,
    detail: str,
    next_step: str,
) -> ProblemDetails:
    """Create a canonical Bazaar Radar ProblemDetails object."""
    return ProblemDetails(
        type=f"https://bazaar-radar.dev/errors/{error_code}",
        title=title,
        status=status,
        detail=detail,
        next_step=next_step,
    )
