from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from jobscout.schemas.job import Job
from jobscout.schemas.search import SearchCriteria


@dataclass
class SourceResult:
    source: str
    jobs: list[Job] = field(default_factory=list)
    error: str | None = None
    available: bool = True


class JobSource(Protocol):
    name: str
    description: str

    async def search(self, criteria: SearchCriteria) -> SourceResult: ...


def source_status(source: JobSource) -> dict[str, str]:
    return {"name": source.name, "description": source.description, "status": "implemented"}
