from __future__ import annotations

from jobscout.schemas.job import Job
from jobscout.schemas.search import SearchCriteria
from jobscout.utils.text import normalize_text


def filter_jobs(jobs: list[Job], criteria: SearchCriteria) -> list[Job]:
    output: list[Job] = []
    for job in jobs:
        if criteria.excluded_keywords and any(
            normalize_text(x) in normalize_text(job.title + " " + (job.description or ""))
            for x in criteria.excluded_keywords
        ):
            continue
        if criteria.excluded_companies and any(
            normalize_text(x) in normalize_text(job.company) for x in criteria.excluded_companies
        ):
            continue
        if criteria.source and job.source.lower() != criteria.source.lower():
            continue
        if (
            criteria.locations
            and job.location
            and not any(
                normalize_text(x) in normalize_text(job.location) for x in criteria.locations
            )
        ):
            continue
        if criteria.active_only and job.status != "active":
            continue
        if not criteria.include_unverified and job.status == "unverified":
            continue
        if job.relevance_score >= criteria.minimum_score:
            output.append(job)
    return sorted(output, key=lambda item: (-item.relevance_score, item.date_posted or 0))[
        : criteria.limit
    ]
