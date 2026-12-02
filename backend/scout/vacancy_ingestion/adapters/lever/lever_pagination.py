from collections.abc import Awaitable, Callable
from typing import Any

import httpx

from scout.vacancy_ingestion.adapters.lever.lever_postings_contracts import (
    LeverPostingsResponse,
)
from scout.vacancy_ingestion.adapters.lever.lever_response_mapper import (
    map_http_failure,
    partial_response,
)


async def retrieve_posting_pages(
    client: httpx.AsyncClient,
    endpoint: str,
    page_size: int,
    max_pages: int,
    on_page: Callable[[list[dict[str, Any]]], Awaitable[None]] | None = None,
) -> LeverPostingsResponse:
    jobs: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for page_number in range(max_pages):
        page = await request_posting_page(
            client, endpoint, page_number, page_size, jobs
        )
        if isinstance(page, LeverPostingsResponse):
            if on_page and page_number and page.outcome != "partial":
                return partial_response(
                    jobs, page_number, page.detail or "Lever page retrieval failed."
                )
            return page
        identifiers = [job.get("id") for job in page]
        if any(not isinstance(item, str) or not item.strip() for item in identifiers):
            return partial_response(
                jobs, page_number + 1, "Lever returned a missing posting ID."
            )
        if len(set(identifiers)) != len(identifiers) or any(
            item in seen_ids for item in identifiers
        ):
            return partial_response(
                jobs, page_number + 1, "Lever returned a duplicate posting ID."
            )
        seen_ids.update(identifiers)
        if on_page:
            await on_page(page)
        else:
            jobs.extend(page)
        if len(page) < page_size:
            return LeverPostingsResponse(
                "success" if seen_ids else "empty", jobs, page_number + 1, True
            )
    return partial_response(
        jobs, max_pages, "Lever pagination reached the configured page limit."
    )


async def request_posting_page(client, endpoint, page_number, page_size, jobs):
    try:
        response = await client.get(
            endpoint,
            params={
                "mode": "json",
                "skip": page_number * page_size,
                "limit": page_size,
            },
        )
    except (httpx.TimeoutException, httpx.TransportError):
        return partial_response(
            jobs, page_number, "Lever request failed or timed out.", "transient_failure"
        )
    failure = map_http_failure(response, jobs, page_number)
    if failure:
        return failure
    try:
        page = response.json()
    except ValueError:
        return partial_response(
            jobs, page_number, "Lever returned invalid JSON.", "malformed"
        )
    if not isinstance(page, list) or not all(isinstance(item, dict) for item in page):
        return partial_response(
            jobs,
            page_number,
            "Lever postings response must be a JSON array.",
            "malformed",
        )
    return page
