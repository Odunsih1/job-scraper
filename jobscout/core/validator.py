from __future__ import annotations

from datetime import UTC

from jobscout.schemas.job import Job
from jobscout.utils.dates import utc_now


def validate_job(job: Job) -> Job:
    if job.application_deadline and job.application_deadline.astimezone(UTC) < utc_now():
        job.status = "expired"
        job.verification_reason = "Advertised application deadline has passed"
    else:
        job.status = "unverified"
        job.verification_reason = (
            "Listing was returned by a public source; URL verification was not performed"
        )
    job.last_verified_at = utc_now()
    return job
