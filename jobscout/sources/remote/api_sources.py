from __future__ import annotations

import logging
from typing import Any

from jobscout.schemas.job import Job
from jobscout.schemas.search import SearchCriteria
from jobscout.sources.base import SourceResult
from jobscout.utils.dates import parse_date
from jobscout.utils.http_client import HttpClient
from jobscout.utils.text import clean_text

LOGGER = logging.getLogger(__name__)


class RemotiveSource:
    name = "remotive"
    description = "Remotive public remote jobs API"

    def __init__(self, client: HttpClient):
        self.client = client

    async def search(self, criteria: SearchCriteria) -> SourceResult:
        try:
            query = "+".join(criteria.keywords)
            data = await self.client.get_json(
                f"https://remotive.com/api/remote-jobs?search={query}"
            )
            jobs = [
                _remotive_job(item)
                for item in (data.get("jobs", []) if isinstance(data, dict) else [])
            ]
            return SourceResult(self.name, [job for job in jobs if job])
        except Exception as exc:  # source isolation is intentional
            LOGGER.warning("%s failed: %s", self.name, exc)
            return SourceResult(self.name, error=str(exc), available=False)


def _remotive_job(item: dict[str, Any]) -> Job | None:
    url = item.get("url")
    title = clean_text(item.get("title"))
    if not url or not title:
        return None
    return Job(
        external_id=str(item.get("id")) if item.get("id") else None,
        title=title,
        company=clean_text(item.get("company_name")),
        location=clean_text(item.get("candidate_required_location")),
        country=None,
        work_mode="remote",
        employment_type=clean_text(item.get("job_type")),
        description=clean_text(item.get("description")),
        date_posted=parse_date(item.get("publication_date")),
        job_url=url,
        application_url=url,
        source="remotive",
    ).with_hash()


class RemoteOKSource:
    name = "remoteok"
    description = "Remote OK public jobs API"

    def __init__(self, client: HttpClient):
        self.client = client

    async def search(self, criteria: SearchCriteria) -> SourceResult:
        try:
            data = await self.client.get_json("https://remoteok.com/api")
            entries = data[1:] if isinstance(data, list) else []
            terms = [term.lower() for term in criteria.keywords]
            jobs = [_remoteok_job(item) for item in entries if _matches_terms(item, terms)]
            return SourceResult(self.name, [job for job in jobs if job])
        except Exception as exc:
            LOGGER.warning("%s failed: %s", self.name, exc)
            return SourceResult(self.name, error=str(exc), available=False)


def _matches_terms(item: dict[str, Any], terms: list[str]) -> bool:
    text = " ".join(str(item.get(key, "")) for key in ("position", "description", "tags")).lower()
    return any(term in text for term in terms)


def _remoteok_job(item: dict[str, Any]) -> Job | None:
    url = item.get("url") or (
        f"https://remoteok.com/remote-jobs/{item.get('id')}" if item.get("id") else None
    )
    title = clean_text(item.get("position"))
    if not url or not title:
        return None
    salary_min = _number(item.get("salary_min"))
    salary_max = _number(item.get("salary_max"))
    return Job(
        external_id=str(item.get("id")) if item.get("id") else None,
        title=title,
        company=clean_text(item.get("company")),
        location=clean_text(item.get("location")) or "Remote",
        work_mode="remote",
        description=clean_text(item.get("description")),
        skills=[str(tag) for tag in item.get("tags", []) if tag],
        salary_min=salary_min,
        salary_max=salary_max,
        salary_currency="USD" if salary_min or salary_max else None,
        date_posted=parse_date(item.get("date")),
        job_url=url,
        application_url=url,
        source="remoteok",
    ).with_hash()


class ArbeitnowSource:
    name = "arbeitnow"
    description = "Arbeitnow public job board API"

    def __init__(self, client: HttpClient):
        self.client = client

    async def search(self, criteria: SearchCriteria) -> SourceResult:
        try:
            data = await self.client.get_json("https://www.arbeitnow.com/api/job-board-api")
            entries = data.get("data", []) if isinstance(data, dict) else []
            terms = [term.lower() for term in criteria.keywords]
            jobs = [_arbeitnow_job(item) for item in entries if _matches_terms(item, terms)]
            return SourceResult(self.name, [job for job in jobs if job])
        except Exception as exc:
            LOGGER.warning("%s failed: %s", self.name, exc)
            return SourceResult(self.name, error=str(exc), available=False)


def _arbeitnow_job(item: dict[str, Any]) -> Job | None:
    title = clean_text(item.get("title"))
    url = item.get("url")
    if not title or not url:
        return None
    return Job(
        external_id=str(item.get("slug")) if item.get("slug") else None,
        title=title,
        company=clean_text(item.get("company_name")),
        location=clean_text(item.get("location")),
        work_mode="remote" if item.get("remote") else "unknown",
        description=clean_text(item.get("description")),
        skills=[str(tag) for tag in item.get("tags", []) if tag],
        date_posted=parse_date(item.get("created_at")),
        job_url=url,
        application_url=url,
        source="arbeitnow",
    ).with_hash()


def _number(value: Any) -> float | None:
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None
