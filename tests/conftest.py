from datetime import UTC, datetime

import pytest

from jobscout.schemas.job import Job


@pytest.fixture
def sample_job() -> Job:
    return Job(
        title="Frontend Developer",
        company="Acme",
        location="Lagos, Nigeria",
        description="React and JavaScript",
        job_url="https://example.com/jobs/1",
        source="test",
        date_posted=datetime.now(UTC),
    ).with_hash()
