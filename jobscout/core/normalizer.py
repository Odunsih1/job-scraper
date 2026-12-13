"""Conservative normalization and configurable keyword expansion."""

from __future__ import annotations

from jobscout.schemas.job import Job
from jobscout.utils.text import clean_text

DEFAULT_EXPANSIONS: dict[str, list[str]] = {
    "frontend developer": [
        "Frontend Engineer",
        "Front End Developer",
        "React Developer",
        "UI Developer",
        "JavaScript Developer",
    ],
    "accessibility engineer": [
        "Web Accessibility Specialist",
        "Digital Accessibility Engineer",
        "Accessibility Developer",
        "WCAG Specialist",
    ],
    "customer service": [
        "Customer Support",
        "Customer Care Representative",
        "Client Service Officer",
        "Customer Experience Associate",
    ],
    "sales representative": [
        "Sales Executive",
        "Sales Associate",
        "Sales Officer",
        "Field Sales Agent",
    ],
}


def expand_keywords(keywords: list[str], enabled: bool = True) -> list[str]:
    if not enabled:
        return list(dict.fromkeys(keywords))
    expanded = list(keywords)
    for keyword in keywords:
        expanded.extend(DEFAULT_EXPANSIONS.get(keyword.lower().strip(), []))
    return list(dict.fromkeys(expanded))


def normalize_job(job: Job) -> Job:
    for field in ("title", "company", "location", "description", "qualification"):
        setattr(job, field, clean_text(getattr(job, field)))
    return job
