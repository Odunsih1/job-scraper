from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field

from jobscout.config import Settings
from jobscout.core.deduplicator import deduplicate
from jobscout.core.filters import filter_jobs
from jobscout.core.normalizer import expand_keywords, normalize_job
from jobscout.core.relevance import score_job
from jobscout.core.scam_detector import detect_risks
from jobscout.core.validator import validate_job
from jobscout.database.connection import Base, session_factory
from jobscout.database.repositories import JobRepository, record_search
from jobscout.schemas.job import Job
from jobscout.schemas.search import SearchCriteria
from jobscout.sources.base import JobSource, SourceResult

LOGGER = logging.getLogger(__name__)


@dataclass
class SearchReport:
    jobs: list[Job] = field(default_factory=list)
    source_results: list[SourceResult] = field(default_factory=list)
    duplicates_removed: int = 0
    new_jobs: int = 0


class SearchEngine:
    def __init__(self, settings: Settings, sources: list[JobSource]):
        self.settings = settings
        self.sources = sources
        self.session_factory = session_factory(settings.database_url)
        Base.metadata.create_all(self.session_factory.kw["bind"])

    async def search(self, criteria: SearchCriteria) -> SearchReport:
        source_criteria = criteria.model_copy(
            update={"keywords": expand_keywords(criteria.keywords)}
        )
        tasks = [
            source.search(source_criteria)
            for source in self.sources
            if _source_allowed(source.name, criteria)
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        source_results = []
        raw_jobs: list[Job] = []
        for result in results:
            if isinstance(result, Exception):
                source_results.append(SourceResult("unknown", error=str(result), available=False))
            else:
                source_results.append(result)
                raw_jobs.extend(result.jobs)
        unique, removed = deduplicate(raw_jobs)
        jobs = [filter_job(job, criteria) for job in unique]
        jobs = [job for job in jobs if job is not None]
        report = SearchReport(
            jobs=filter_jobs(jobs, criteria),
            source_results=source_results,
            duplicates_removed=removed,
        )
        with self.session_factory() as session:
            repository = JobRepository(session)
            for job in report.jobs:
                _, is_new = repository.upsert(job)
                report.new_jobs += int(is_new)
            record_search(session, criteria, len(report.jobs))
        return report

    def stored_jobs(self, criteria: SearchCriteria) -> list[Job]:
        with self.session_factory() as session:
            return JobRepository(session).list(criteria)

    def get_job(self, job_id: str) -> Job | None:
        with self.session_factory() as session:
            return JobRepository(session).get(job_id)


def filter_job(job: Job, criteria: SearchCriteria) -> Job | None:
    normalize_job(job)
    if (
        criteria.locations
        and job.location
        and not any(x.lower() in job.location.lower() for x in criteria.locations)
    ):
        if job.work_mode != "remote" or not criteria.remote:
            return None
    validate_job(job)
    score_job(job, criteria)
    detect_risks(job)
    return job


def _source_allowed(name: str, criteria: SearchCriteria) -> bool:
    if criteria.source:
        return name.lower() == criteria.source.lower()
    if name == "web_discovery":
        return criteria.mode.value != "quick"
    return True
