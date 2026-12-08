"""Entry-point plugin discovery for open-core extensions."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from importlib.metadata import EntryPoint, entry_points
from typing import Any

from bazaar_radar.ports.catalog_port import ICatalogProvider
from bazaar_radar.ports.source_port import ISourceProvider

PLUGIN_ENTRY_POINT_GROUP = "bazaar_radar.plugins"
_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class PluginRegistry:
    """Loaded plugins discovered via Python entry points."""

    loaded: dict[str, Any] = field(default_factory=dict)
    errors: dict[str, str] = field(default_factory=dict)

    def get(self, name: str) -> Any | None:
        return self.loaded.get(name)

    def resolve_providers(self) -> tuple[ICatalogProvider | None, list[ISourceProvider]]:
        """Extract the first ICatalogProvider and all ISourceProvider instances from plugins."""
        catalog: ICatalogProvider | None = None
        sources: list[ISourceProvider] = []
        for plugin in self.loaded.values():
            candidate = plugin
            if isinstance(plugin, type) or (
                callable(plugin) and not isinstance(plugin, (ICatalogProvider, ISourceProvider))
            ):
                try:
                    candidate = plugin()
                except Exception as exc:
                    _LOGGER.warning("Skipping failed plugin factory %r: %s", plugin, exc)
                    continue
            if catalog is None and isinstance(candidate, ICatalogProvider):
                catalog = candidate
            if isinstance(candidate, ISourceProvider):
                sources.append(candidate)
        return catalog, sources


def list_plugin_entry_points(group: str = PLUGIN_ENTRY_POINT_GROUP) -> tuple[EntryPoint, ...]:
    """Return all registered entry points for the given plugin group."""
    return tuple(entry_points().select(group=group))


def discover_plugins(group: str = PLUGIN_ENTRY_POINT_GROUP) -> PluginRegistry:
    """Load all plugins registered under `bazaar_radar.plugins` without failing core startup."""
    loaded: dict[str, Any] = {}
    errors: dict[str, str] = {}
    for ep in list_plugin_entry_points(group=group):
        try:
            loaded[ep.name] = ep.load()
        except Exception as exc:  # pragma: no cover - defensive isolation for external plugins
            errors[ep.name] = f"{type(exc).__name__}: {exc}"
    return PluginRegistry(loaded=loaded, errors=errors)
