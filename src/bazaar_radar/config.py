"""Runtime configuration loaded from environment variables with safe defaults."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def _default_locales_dir() -> Path:
    repo_locales = Path(__file__).resolve().parents[2] / "locales"
    if repo_locales.is_dir():
        return repo_locales
    return Path(__file__).resolve().parent / "_locales"


class Settings(BaseSettings):
    """Application settings for Bazaar Radar."""

    model_config = SettingsConfigDict(
        env_prefix="BAZAAR_RADAR_",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    default_locale: str = Field(default="en", min_length=2, max_length=10)
    db_path: Path = Field(default=Path(".bazaar-radar/memory.db"))
    ephemeral_ttl_hours: int = Field(default=48, ge=1, le=168)
    slop_max_rows: int = Field(default=500_000, ge=100, le=500_000)
    max_concurrency: int = Field(default=8, ge=1, le=64)
    fetch_connect_timeout_s: float = Field(default=5.0, gt=0.0, le=30.0)
    fetch_read_timeout_s: float = Field(default=10.0, gt=0.0, le=60.0)
    fetch_max_bytes: int = Field(default=400_000, ge=16_384, le=5_000_000)
    domain_cooldown_s: float = Field(default=1800.0, ge=0.0, le=86_400.0)
    outbound_proxy: str | None = Field(default=None)
    searxng_url: str | None = Field(default=None)
    enable_ddgs_fallback: bool = Field(default=False)
    enable_jina_fallback: bool = Field(default=False)
    max_price_age_hours: int = Field(default=24, ge=1, le=720)
    signing_key_b64: str | None = Field(default=None)
    mcp_host: str = Field(default="127.0.0.1")
    mcp_port: int = Field(default=8088, ge=1, le=65535)
    locales_dir: Path = Field(default_factory=_default_locales_dir)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
