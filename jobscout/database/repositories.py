from __future__ import annotations

import hashlib
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from jobscout.database.models import ApplicationTracker, JobRecord, SavedSearch, SearchHistory
from jobscout.schemas.job import Job
from jobscout.schemas.search import SearchCriteria
from jobscout.utils.text import canonical_url, normalize_text


def make_job_id(job: Job) -> str:
    basis = canonical_url(str(job.job_url)) or f"{job.title}|{job.company}|{job.location}"
    return hashlib.sha256(basis.encode()).hexdigest()[:24]


class JobRepository:
    def __init__(self, session: Session):
        self.session = session

    def upsert(self, job: Job) -> tuple[Job, bool]:
        now = datetime.now(UTC)
        job.id = job.id or make_job_id(job)
        job.first_discovered_at = job.first_discovered_at or now
        job.last_seen_at = now
        record = self.session.get(JobRecord, job.id)
        is_new = record is None
        data = job.model_dump(mode="python")
        data["job_url"] = str(data["job_url"])
        for key in ("application_url", "company_website"):
            if data.get(key):
                data[key] = str(data[key])
        if record is None:
            record = JobRecord(**data)
            self.session.add(record)
        else:
            for key, value in data.items():
                if key != "id" and value is not None:
                    setattr(record, key, value)
        self.session.commit()
        return Job.model_validate(record.__dict__), is_new

    def list(self, criteria: SearchCriteria) -> list[Job]:
        records = self.session.scalars(
            select(JobRecord).order_by(JobRecord.relevance_score.desc())
        ).all()
        jobs = [Job.model_validate(record.__dict__) for record in records]
        return [job for job in jobs if _matches(job, criteria)][: criteria.limit]

    def get(self, job_id: str) -> Job | None:
        record = self.session.get(JobRecord, job_id)
        return Job.model_validate(record.__dict__) if record else None


def _matches(job: Job, criteria: SearchCriteria) -> bool:
    haystack = normalize_text(
        " ".join(
            filter(
                None, [job.title, job.company, job.description, job.skills and " ".join(job.skills)]
            )
        )
    )
    if any(normalize_text(term) in haystack for term in criteria.excluded_keywords):
        return False
    if any(
        normalize_text(company) in normalize_text(job.company)
        for company in criteria.excluded_companies
    ):
        return False
    if criteria.source and job.source.lower() != criteria.source.lower():
        return False
    if criteria.active_only and job.status != "active":
        return False
    if not criteria.include_unverified and job.status == "unverified":
        return False
    if job.relevance_score < criteria.minimum_score:
        return False
    if criteria.locations and not any(
        normalize_text(location) in normalize_text(job.location) for location in criteria.locations
    ):
        return False
    if criteria.days and job.date_posted:
        posted = job.date_posted
        if posted.tzinfo is None:
            posted = posted.replace(tzinfo=UTC)
        if posted < criteria.cutoff():
            return False
    return any(normalize_text(keyword) in haystack for keyword in criteria.keywords)


class SavedSearchRepository:
    def __init__(self, session: Session):
        self.session = session

    def save(self, name: str, criteria: SearchCriteria) -> None:
        now = datetime.now(UTC)
        record = self.session.get(SavedSearch, name) or SavedSearch(name=name, created_at=now)
        record.criteria = criteria.model_dump(mode="json")
        record.updated_at = now
        self.session.add(record)
        self.session.commit()

    def get(self, name: str) -> SearchCriteria | None:
        record = self.session.get(SavedSearch, name)
        return SearchCriteria.model_validate(record.criteria) if record else None

    def all(self) -> list[SavedSearch]:
        return list(self.session.scalars(select(SavedSearch).order_by(SavedSearch.name)))

    def delete(self, name: str) -> bool:
        record = self.session.get(SavedSearch, name)
        if not record:
            return False
        self.session.delete(record)
        self.session.commit()
        return True


def record_search(session: Session, criteria: SearchCriteria, count: int) -> None:
    session.add(
        SearchHistory(
            criteria=criteria.model_dump(mode="json"),
            result_count=count,
            created_at=datetime.now(UTC),
        )
    )
    session.commit()


def track_application(session: Session, job_id: str, status: str, notes: str | None = None) -> None:
    record = session.get(ApplicationTracker, job_id) or ApplicationTracker(job_id=job_id)
    record.status = status
    record.notes = notes
    session.add(record)
    session.commit()
