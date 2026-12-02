import asyncio

import httpx

from scout.vacancy_ingestion.adapters.lever.lever_postings_client import (
    LeverPostingsClient,
)


def test_streaming_emits_pages_without_accumulating_jobs():
    def handler(request):
        page = (
            [{"id": "one"}, {"id": "two"}]
            if "skip=0" in request.url.query.decode()
            else [{"id": "three"}]
        )
        return httpx.Response(200, json=page)

    async def run():
        batches = []

        async def emit(page):
            batches.append([item["id"] for item in page])

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            result = await LeverPostingsClient(client, page_size=2).retrieve_stream(
                "demo", "global", emit
            )
        return result, batches

    result, batches = asyncio.run(run())
    assert result.complete and result.jobs == []
    assert batches == [["one", "two"], ["three"]]


def test_later_rate_limit_after_streamed_page_is_partial():
    def handler(request):
        if "skip=0" in request.url.query.decode():
            return httpx.Response(200, json=[{"id": "one"}, {"id": "two"}])
        return httpx.Response(429)

    async def run():
        batches = []

        async def emit(page):
            batches.extend(page)

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            result = await LeverPostingsClient(client, page_size=2).retrieve_stream(
                "demo", "global", emit
            )
        return result, batches

    result, batches = asyncio.run(run())
    assert result.outcome == "partial" and not result.complete
    assert len(batches) == 2
