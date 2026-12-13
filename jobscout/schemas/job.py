from __future__ import annotations

import hashlib
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class Job(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str | None = None
    external_id: str | None = None
    title: str
    company: str | None = None
    location: str | None = None
    city: str | None = None
    state: str | None = None
    country: str | None = None
    work_mode: str = "unknown"
    employment_type: str | None = None
    experience_level: str | None = None
    minimum_experience_years: int | None = None
    qualification: str | None = None
    description: str | None = None
    responsibilities: str | None = None
    requirements: str | None = None
    skills: list[str] = Field(default_factory=list)
    salary_min: float | None = None
    salary_max: float | None = None
    salary_currency: str | None = None
    salary_period: str | None = None
    date_posted: datetime | None = None
    application_deadline: datetime | None = None
    job_url: HttpUrl | str
    application_url: HttpUrl | str | None = None
    company_website: HttpUrl | str | None = None
    source: str
    additional_sources: list[str] = Field(default_factory=list)
    visa_sponsorship: str = "unknown"
    remote_eligibility: str | None = None
    status: str = "unverified"
    verification_reason: str | None = None
    relevance_score: float = 0
    relevance_explanation: list[str] = Field(default_factory=list)
    risk_flags: list[str] = Field(default_factory=list)
    first_discovered_at: datetime | None = None
    last_seen_at: datetime | None = None
    last_verified_at: datetime | None = None
    content_hash: str | None = None

    def with_hash(self) -> Job:
        payload = "|".join(
            str(getattr(self, key) or "") for key in ("title", "company", "location", "description")
        )
        self.content_hash = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        return self

    def as_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")
