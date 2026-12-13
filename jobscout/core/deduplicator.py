from __future__ import annotations

from jobscout.schemas.job import Job
from jobscout.utils.text import canonical_url, normalize_text


def deduplicate(jobs: list[Job]) -> tuple[list[Job], int]:
    unique: dict[str, Job] = {}
    removed = 0
    for job in jobs:
        key = (
            canonical_url(str(job.job_url))
            or job.content_hash
            or "|".join(
                (
                    normalize_text(job.title),
                    normalize_text(job.company),
                    normalize_text(job.location),
                )
            )
        )
        existing = unique.get(key)
        if existing is None:
            unique[key] = job
            continue
        removed += 1
        if _is_direct(job) and not _is_direct(existing):
            job.additional_sources = list(
                dict.fromkeys(existing.additional_sources + [existing.source])
            )
            unique[key] = job
        else:
            existing.additional_sources = list(
                dict.fromkeys(existing.additional_sources + [job.source])
            )
    return list(unique.values()), removed


def _is_direct(job: Job) -> bool:
    return job.source in {"greenhouse", "lever", "ashby", "company"}
