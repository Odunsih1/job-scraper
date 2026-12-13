from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from jobscout.config import Settings
from jobscout.utils.http_client import HttpClient


@dataclass(frozen=True)
class SearchHit:
    title: str
    url: str
    snippet: str | None = None


class SearchProvider(Protocol):
    name: str

    async def search(self, query: str, limit: int) -> list[SearchHit]: ...


class BraveSearchProvider:
    name = "brave"
    endpoint = "https://api.search.brave.com/res/v1/web/search"

    def __init__(self, client: HttpClient, api_key: str):
        self.client = client
        self.api_key = api_key

    async def search(self, query: str, limit: int) -> list[SearchHit]:
        data = await self.client.get_json(
            self.endpoint,
            params={"q": query, "count": min(limit, 20)},
            headers={"X-Subscription-Token": self.api_key, "Accept": "application/json"},
        )
        results = data.get("web", {}).get("results", []) if isinstance(data, dict) else []
        return _hits(results)


class SerperSearchProvider:
    name = "serper"
    endpoint = "https://google.serper.dev/search"

    def __init__(self, client: HttpClient, api_key: str):
        self.client = client
        self.api_key = api_key

    async def search(self, query: str, limit: int) -> list[SearchHit]:
        data = await self.client.post_json(
            self.endpoint,
            {"q": query, "num": min(limit, 20)},
            headers={"X-API-KEY": self.api_key, "Content-Type": "application/json"},
        )
        results = data.get("organic", []) if isinstance(data, dict) else []
        return _hits(results)


class SerpApiSearchProvider:
    name = "serpapi"
    endpoint = "https://serpapi.com/search.json"

    def __init__(self, client: HttpClient, api_key: str):
        self.client = client
        self.api_key = api_key

    async def search(self, query: str, limit: int) -> list[SearchHit]:
        data = await self.client.get_json(
            self.endpoint,
            params={"engine": "google", "q": query, "num": min(limit, 20), "api_key": self.api_key},
        )
        results = data.get("organic_results", []) if isinstance(data, dict) else []
        return _hits(results)


def _hits(results: list[dict]) -> list[SearchHit]:
    hits: list[SearchHit] = []
    for item in results:
        title = item.get("title")
        url = item.get("link") or item.get("url")
        if title and url and isinstance(url, str) and url.startswith(("http://", "https://")):
            hits.append(SearchHit(str(title), url, item.get("snippet") or item.get("description")))
    return hits


def build_search_provider(settings: Settings, client: HttpClient) -> SearchProvider | None:
    provider = (settings.search_provider or "").lower().strip()
    if provider == "brave" and settings.brave_search_api_key:
        return BraveSearchProvider(client, settings.brave_search_api_key)
    if provider == "serper" and settings.serper_api_key:
        return SerperSearchProvider(client, settings.serper_api_key)
    if provider == "serpapi" and settings.serpapi_api_key:
        return SerpApiSearchProvider(client, settings.serpapi_api_key)
    return None
