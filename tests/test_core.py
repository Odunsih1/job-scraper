from jobscout.core.deduplicator import deduplicate
from jobscout.core.relevance import score_job
from jobscout.core.scam_detector import detect_risks
from jobscout.schemas.search import SearchCriteria


def test_relevance_explains_matches(sample_job):
    criteria = SearchCriteria(keywords=["Frontend Developer"], locations=["Lagos"], minimum_score=0)
    scored = score_job(sample_job, criteria)
    assert scored.relevance_score >= 50
    assert scored.relevance_explanation


def test_duplicate_urls_merge_sources(sample_job):
    second = sample_job.model_copy(update={"source": "other"})
    jobs, removed = deduplicate([sample_job, second])
    assert len(jobs) == 1
    assert removed == 1
    assert "other" in jobs[0].additional_sources


def test_scam_flags_are_explanatory(sample_job):
    flagged = sample_job.model_copy(
        update={"description": "Pay before employment and send bank details"}
    )
    detect_risks(flagged)
    assert len(flagged.risk_flags) == 2
