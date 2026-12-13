from __future__ import annotations

import asyncio
import json
import logging
import re
from collections.abc import Iterable
from typing import Any
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from jobscout.schemas.job import Job
from jobscout.schemas.search import SearchCriteria
from jobscout.sources.base import SourceResult
from jobscout.sources.web_search.providers import SearchHit, SearchProvider
from jobscout.utils.dates import parse_date
from jobscout.utils.http_client import HttpClient
from jobscout.utils.text import canonical_url, clean_text

LOGGER = logging.getLogger(__name__)


class WebDiscoverySource:
    name = "web_discovery"
    description = "Search-engine discovery of public employer and recruitment pages"

    def __init__(
        self,
        client: HttpClient,
        provider: SearchProvider | None,
        max_concurrent_requests: int = 5,
    ):
        self.client = client
        self.provider = provider
        self.semaphore = asyncio.Semaphore(max_concurrent_requests)

    async def search(self, criteria: SearchCriteria) -> SourceResult:
        if self.provider is None:
            return SourceResult(
                self.name,
                error="No web search provider configured; set SEARCH_PROVIDER and its API key",
                available=False,
            )
        try:
            hits = await self._search_hits(criteria)
            jobs = await asyncio.gather(*(self._fetch_hit(hit) for hit in hits))
            return SourceResult(self.name, [job for job in jobs if job])
        except Exception as exc:
            LOGGER.warning("%s failed: %s", self.name, exc)
            return SourceResult(self.name, error=str(exc), available=False)

    async def _search_hits(self, criteria: SearchCriteria) -> list[SearchHit]:
        queries = _build_queries(criteria)
        results = await asyncio.gather(
            *(self.provider.search(query, min(criteria.limit, 10)) for query in queries),
            return_exceptions=True,
        )
        seen: set[str] = set()
        hits: list[SearchHit] = []
        for result in results:
            if isinstance(result, Exception):
                LOGGER.warning("Web search query failed: %s", result)
                continue
            for hit in result:
                key = canonical_url(hit.url)
                if key and key not in seen:
                    seen.add(key)
                    hits.append(hit)
        return hits[: criteria.limit]

    async def _fetch_hit(self, hit: SearchHit) -> Job | None:
        async with self.semaphore:
            try:
                html = await self.client.get_text(hit.url)
                return extract_job_from_html(hit.url, html, hit)
            except Exception as exc:
                LOGGER.debug("Could not extract %s: %s", hit.url, exc)
                return None


def _build_queries(criteria: SearchCriteria) -> list[str]:
    locations = criteria.locations or [""]
    queries: list[str] = []
    for keyword in criteria.keywords[:5]:
        for location in locations[:3]:
            suffix = f' "{location}"' if location else ""
            queries.extend(
                [
                    f'"{keyword}" jobs{suffix}',
                    f'"{keyword}" vacancy hiring{suffix}',
                ]
            )
    if criteria.remote:
        queries.extend(f'"{keyword}" remote jobs' for keyword in criteria.keywords[:5])
    return list(dict.fromkeys(queries))[:12]


def extract_job_from_html(url: str, document: str, hit: SearchHit | None = None) -> Job | None:
    soup = BeautifulSoup(document, "lxml")
    structured = _find_job_posting(soup)
    if structured:
        return _job_from_structured_data(url, structured)
    if hit and _looks_like_job_page(url, document):
        return Job(
            title=clean_text(hit.title) or "Untitled vacancy",
            description=clean_text(hit.snippet),
            job_url=url,
            application_url=url,
            source="web_discovery",
        ).with_hash()
    return None


def _find_job_posting(soup: BeautifulSoup) -> dict[str, Any] | None:
    for script in soup.find_all("script", {"type": "application/ld+json"}):
        try:
            data = json.loads(script.string or script.get_text())
        except (TypeError, json.JSONDecodeError):
            continue
        for candidate in _walk_json(data):
            types = candidate.get("@type", [])
            types = types if isinstance(types, list) else [types]
            if "JobPosting" in types:
                return candidate
    return None


def _walk_json(value: Any) -> Iterable[dict[str, Any]]:
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from _walk_json(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk_json(child)


def _job_from_structured_data(url: str, data: dict[str, Any]) -> Job | None:
    title = clean_text(data.get("title"))
    if not title:
        return None
    organization = data.get("hiringOrganization") or {}
    if isinstance(organization, list):
        organization = organization[0] if organization else {}
    location = _location(data.get("jobLocation"))
    remote = str(data.get("jobLocationType", "")).lower() == "telecommute"
    description = clean_text(_strip_html(data.get("description")))
    salary = data.get("baseSalary") or {}
    if isinstance(salary, list):
        salary = salary[0] if salary else {}
    value = salary.get("value", {}) if isinstance(salary, dict) else {}
    if not isinstance(value, dict):
        value = {}
    return Job(
        external_id=str(data.get("identifier", {}).get("value"))
        if isinstance(data.get("identifier"), dict)
        else None,
        title=title,
        company=clean_text(organization.get("name")) if isinstance(organization, dict) else None,
        location=location or ("Remote" if remote else None),
        work_mode="remote" if remote else "unknown",
        employment_type=clean_text(data.get("employmentType")),
        description=description,
        salary_min=_number(value.get("minValue")),
        salary_max=_number(value.get("maxValue")),
        salary_currency=clean_text(salary.get("currency")) if isinstance(salary, dict) else None,
        date_posted=parse_date(data.get("datePosted")),
        application_deadline=parse_date(data.get("validThrough")),
        job_url=data.get("url") or url,
        application_url=data.get("url") or url,
        company_website=organization.get("sameAs") or organization.get("url")
        if isinstance(organization, dict)
        else None,
        source="web_discovery",
        remote_eligibility=clean_text(_remote_eligibility(data)),
    ).with_hash()


def _location(value: Any) -> str | None:
    locations = value if isinstance(value, list) else [value]
    parts: list[str] = []
    for item in locations:
        address = item.get("address", item) if isinstance(item, dict) else {}
        if not isinstance(address, dict):
            continue
        parts.extend(
            str(address.get(key))
            for key in ("addressLocality", "addressRegion", "addressCountry")
            if address.get(key)
        )
    return ", ".join(dict.fromkeys(parts)) or None


def _remote_eligibility(data: dict[str, Any]) -> str | None:
    requirements = data.get("applicantLocationRequirements")
    if not requirements:
        return None
    if isinstance(requirements, list):
        return ", ".join(str(item.get("name", item)) for item in requirements)
    if isinstance(requirements, dict):
        return str(requirements.get("name")) if requirements.get("name") else None
    return str(requirements)


def _strip_html(value: Any) -> str | None:
    if not value:
        return None
    return BeautifulSoup(str(value), "lxml").get_text(" ", strip=True)


def _looks_like_job_page(url: str, document: str) -> bool:
    path = urlparse(url).path.lower()
    text = BeautifulSoup(document, "lxml").get_text(" ", strip=True).lower()
    return bool(re.search(r"/(jobs?|careers?|vacancies?|opportunities?)(/|$)", path)) and any(
        marker in text
        for marker in ("apply now", "job description", "requirements", "responsibilities")
    )


def _number(value: Any) -> float | None:
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None
