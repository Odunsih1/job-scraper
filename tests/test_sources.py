import respx
from httpx import Response

from jobscout.schemas.search import SearchCriteria
from jobscout.sources.remote.api_sources import RemotiveSource
from jobscout.utils.http_client import HttpClient


@respx.mock
async def test_remotive_adapter_maps_public_payload():
    respx.get("https://remotive.com/api/remote-jobs?search=React+Developer").mock(
        return_value=Response(
            200,
            json={
                "jobs": [
                    {
                        "id": 1,
                        "title": "React Developer",
                        "company_name": "Acme",
                        "url": "https://example.com/1",
                    }
                ]
            },
        )
    )
    result = await RemotiveSource(HttpClient(5, "test-agent")).search(
        SearchCriteria(keywords=["React Developer"])
    )
    assert result.error is None
    assert result.jobs[0].company == "Acme"
