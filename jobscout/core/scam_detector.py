from __future__ import annotations

import re

from jobscout.schemas.job import Job


def detect_risks(job: Job) -> Job:
    text = " ".join(
        filter(None, [job.title, job.company, job.description, str(job.application_url)])
    )
    lower = text.lower()
    flags: list[str] = []
    if re.search(r"application fee|pay before|registration fee|upfront payment", lower):
        flags.append("Requests or mentions an upfront application/payment fee")
    if re.search(r"bank(?:ing)? details|atm pin|online banking password", lower):
        flags.append("Requests sensitive banking credentials")
    if re.search(r"earn \$?\d{4,} (?:daily|weekly)|guaranteed income", lower):
        flags.append("Contains an unusually strong earnings promise")
    if not job.company:
        flags.append("Employer identity is not available")
    job.risk_flags = flags
    return job
