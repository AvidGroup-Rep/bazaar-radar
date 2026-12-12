"""Built-in open-core research source providers (RSS, Web, MetaSearch & YouTube Transcript)."""

from __future__ import annotations

from bazaar_radar.research.providers.metasearch_provider import MetaSearchSourceProvider
from bazaar_radar.research.providers.rss_provider import RssSourceProvider
from bazaar_radar.research.providers.web_provider import WebSourceProvider
from bazaar_radar.research.providers.youtube_transcript_provider import YouTubeTranscriptProvider

__all__ = [
    "MetaSearchSourceProvider",
    "RssSourceProvider",
    "WebSourceProvider",
    "YouTubeTranscriptProvider",
]
