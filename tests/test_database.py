from jobscout.database.connection import Base, build_engine, session_factory
from jobscout.database.repositories import JobRepository
from jobscout.schemas.search import SearchCriteria


def test_job_repository_round_trip(tmp_path, sample_job):
    engine = build_engine(f"sqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)
    factory = session_factory(f"sqlite:///{tmp_path / 'test.db'}")
    with factory() as session:
        repository = JobRepository(session)
        stored, is_new = repository.upsert(sample_job)
        assert is_new is True
        assert repository.get(stored.id).title == sample_job.title
        results = repository.list(SearchCriteria(keywords=["Frontend"], minimum_score=0))
        assert len(results) == 1
