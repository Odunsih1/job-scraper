from jobscout.sources.web_search.discovery import extract_job_from_html
from jobscout.sources.web_search.providers import _hits


def test_extracts_schema_org_job_posting():
    document = """
    <html><head><script type="application/ld+json">
    {"@context":"https://schema.org","@type":"JobPosting",
     "title":"Accessibility Engineer","description":"Build accessible products",
     "hiringOrganization":{"@type":"Organization","name":"Acme"},
     "jobLocation":{"address":{"addressLocality":"Lagos","addressCountry":"Nigeria"}},
     "datePosted":"2026-12-01","url":"https://acme.example/jobs/1"}
    </script></head></html>
    """
    job = extract_job_from_html("https://acme.example/jobs/1", document)
    assert job is not None
    assert job.title == "Accessibility Engineer"
    assert job.company == "Acme"
    assert job.location == "Lagos, Nigeria"


def test_search_result_mapping_discards_malformed_entries():
    hits = _hits(
        [
            {"title": "Valid", "link": "https://example.com/job", "snippet": "Apply"},
            {"title": "Missing URL"},
            {"link": "https://example.com/no-title"},
        ]
    )
    assert len(hits) == 1
    assert hits[0].title == "Valid"
