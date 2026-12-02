import asyncio

import httpx

from scout.vacancy_ingestion.adapters.teamtailor.teamtailor_feed_client import (
    TeamtailorFeedClient,
)

BASE = "https://root.teamtailor.com/jobs"
XML = """<rss xmlns:tt="https://teamtailor.com/locations"><channel>
<title>Root</title><link>https://root.teamtailor.com/jobs</link>{items}</channel></rss>"""


def item(identifier):
    return f"<item><guid>{identifier}</guid><title>Engineer</title></item>"


def test_streaming_emits_pages_without_accumulating_jobs():
    def handler(request):
        items = (
            item("one") + item("two")
            if request.url.params["offset"] == "0"
            else item("three")
        )
        return httpx.Response(200, text=XML.format(items=items))

    async def run():
        batches = []

        async def emit(jobs, title):
            batches.append(([job["guid"] for job in jobs], title))

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            result = await TeamtailorFeedClient(client, page_size=2).retrieve_stream(
                BASE, BASE + ".rss", emit
            )
        return result, batches

    result, batches = asyncio.run(run())
    assert result.complete and result.jobs == []
    assert [item[0] for item in batches] == [["one", "two"], ["three"]]
    assert all(item[1] == "Root" for item in batches)


def test_later_rate_limit_after_streamed_page_is_partial():
    def handler(request):
        if request.url.params["offset"] == "0":
            return httpx.Response(200, text=XML.format(items=item("one") + item("two")))
        return httpx.Response(429)

    async def run():
        batches = []

        async def emit(jobs, title):
            batches.extend(jobs)

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            result = await TeamtailorFeedClient(client, page_size=2).retrieve_stream(
                BASE, BASE + ".rss", emit
            )
        return result, batches

    result, batches = asyncio.run(run())
    assert result.outcome == "partial" and not result.complete
    assert len(batches) == 2
