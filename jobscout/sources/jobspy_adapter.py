"""Optional python-jobspy integration; it is never required for basic searches."""

from __future__ import annotations

import asyncio
import logging

from jobscout.schemas.job import Job
from jobscout.schemas.search import SearchCriteria
from jobscout.sources.base import SourceResult

LOGGER = logging.getLogger(__name__)


class JobSpySource:
    name = "jobspy"
    description = "Optional python-jobspy supported job boards"

    def __init__(self, sites: tuple[str, ...] = ("indeed",)):
        self.sites = sites

    async def search(self, criteria: SearchCriteria) -> SourceResult:
        if not self.sites:
            return SourceResult(self.name, error="No JobSpy sites configured", available=False)
        try:
            from jobspy import scrape_jobs
        except ImportError:
            return SourceResult(
                self.name,
                error="Optional dependency python-jobspy is not installed",
                available=False,
            )
        try:
            frame = await asyncio.to_thread(
                scrape_jobs,
                site_name=list(self.sites),
                search_term=" ".join(criteria.keywords),
                location=", ".join(criteria.locations),
                results_wanted=min(criteria.limit, 100),
            )
            jobs = []
            for row in frame.to_dict("records"):
                url = row.get("job_url")
                if not url or not row.get("title"):
                    continue
                jobs.append(
                    Job(
                        title=str(row["title"]),
                        company=row.get("company"),
                        location=row.get("location"),
                        description=row.get("description"),
                        job_url=url,
                        application_url=url,
                        source="jobspy",
                    )
                )
            return SourceResult(self.name, jobs)
        except Exception as exc:
            LOGGER.warning("%s failed: %s", self.name, exc)
            return SourceResult(self.name, error=str(exc), available=False)
