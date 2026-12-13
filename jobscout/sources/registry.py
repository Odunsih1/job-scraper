from __future__ import annotations

from jobscout.config import Settings
from jobscout.sources.base import JobSource, source_status
from jobscout.sources.jobspy_adapter import JobSpySource
from jobscout.sources.remote.api_sources import ArbeitnowSource, RemoteOKSource, RemotiveSource
from jobscout.sources.web_search.discovery import WebDiscoverySource
from jobscout.sources.web_search.providers import build_search_provider
from jobscout.utils.http_client import HttpClient


def build_sources(settings: Settings) -> list[JobSource]:
    client = HttpClient(settings.request_timeout, settings.user_agent)
    provider = build_search_provider(settings, client)
    return [
        RemotiveSource(client),
        RemoteOKSource(client),
        ArbeitnowSource(client),
        JobSpySource(settings.jobspy_sites),
        WebDiscoverySource(client, provider, settings.max_concurrent_requests),
    ]


def registry_status(settings: Settings) -> list[dict[str, str]]:
    return [source_status(source) for source in build_sources(settings)]
