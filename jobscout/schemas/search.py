from __future__ import annotations

from datetime import UTC, datetime, timedelta
from enum import StrEnum

from pydantic import BaseModel, Field, field_validator


class SearchMode(StrEnum):
    QUICK = "quick"
    DEEP = "deep"
    LOCAL = "local"
    REMOTE = "remote"
    DIRECT = "direct"


class SearchCriteria(BaseModel):
    keywords: list[str] = Field(min_length=1)
    locations: list[str] = Field(default_factory=list)
    work_mode: str | None = None
    employment_type: str | None = None
    experience_level: str | None = None
    qualification: str | None = None
    days: int | None = Field(default=7, ge=1, le=3650)
    mode: SearchMode = SearchMode.QUICK
    remote: bool = False
    minimum_salary: float | None = Field(default=None, ge=0)
    maximum_salary: float | None = Field(default=None, ge=0)
    currency: str | None = None
    company: str | None = None
    required_skills: list[str] = Field(default_factory=list)
    excluded_keywords: list[str] = Field(default_factory=list)
    excluded_companies: list[str] = Field(default_factory=list)
    source: str | None = None
    limit: int = Field(default=100, ge=1, le=1000)
    minimum_score: float = Field(default=50, ge=0, le=100)
    active_only: bool = False
    include_unverified: bool = True
    new_only: bool = False

    @field_validator("keywords", "locations", mode="before")
    @classmethod
    def split_values(cls, value: object) -> list[str]:
        if isinstance(value, str):
            return [part.strip() for part in value.split(",") if part.strip()]
        return list(value or [])

    def cutoff(self) -> datetime | None:
        return datetime.now(UTC) - timedelta(days=self.days) if self.days else None
