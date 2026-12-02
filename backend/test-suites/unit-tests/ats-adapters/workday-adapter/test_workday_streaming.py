import asyncio

import httpx

from scout.vacancy_ingestion.adapters.workday.workday_cxs_client import WorkdayCxsClient
from scout.vacancy_ingestion.adapters.workday.workday_source_adapter import (
    WorkdaySourceAdapter,
)

CONFIG = {"host_prefix": "myhcm.wd3", "tenant": "myhcm", "site": "digioutsource"}


def test_workday_stream_emits_detail_batch_before_metadata():
    def handler(request):
        if request.method == "POST":
            return httpx.Response(
                200,
                json={
                    "total": 1,
                    "jobPostings": [
                        {
                            "title": "Engineer",
                            "externalPath": "/job/Dev_JR1",
                            "locationsText": "Cape Town",
                            "bulletFields": ["JR1"],
                        }
                    ],
                },
            )
        return httpx.Response(
            200,
            json={
                "jobPostingInfo": {
                    "jobReqId": "JR1",
                    "title": "Engineer",
                    "jobDescription": "<p>Build software</p>",
                    "location": "Cape Town",
                }
            },
        )

    async def run():
        batches = []

        async def emit(batch):
            batches.append(batch)

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            result = await WorkdaySourceAdapter(
                WorkdayCxsClient(client)
            ).retrieve_stream(CONFIG, emit)
        return result, batches

    result, batches = asyncio.run(run())
    assert result.complete and result.vacancies == []
    assert len(batches) == 1 and batches[0][0].external_job_id == "JR1"
