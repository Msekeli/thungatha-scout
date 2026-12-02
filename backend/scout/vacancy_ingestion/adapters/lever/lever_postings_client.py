import re

import httpx

from scout.vacancy_ingestion.adapters.lever.lever_pagination import (
    retrieve_posting_pages,
)
from scout.vacancy_ingestion.adapters.lever.lever_postings_contracts import (
    LeverPostingsResponse,
)


class LeverPostingsClient:
    def __init__(self, client=None, page_size=100, max_pages=100) -> None:
        self._client = client or httpx.AsyncClient(
            timeout=30.0,
            follow_redirects=False,
            headers={"Accept": "application/json"},
        )
        self._owns_client = client is None
        self._page_size, self._max_pages = page_size, max_pages

    async def close(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def retrieve(self, slug: str, region: str) -> LeverPostingsResponse:
        return await self._retrieve(slug, region)

    async def retrieve_stream(
        self, slug: str, region: str, on_page
    ) -> LeverPostingsResponse:
        return await self._retrieve(slug, region, on_page)

    async def _retrieve(self, slug, region, on_page=None):
        if not isinstance(slug, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", slug):
            raise ValueError("Lever source configuration requires a valid slug.")
        if region not in {"global", "eu"}:
            raise ValueError("Lever region must be 'global' or 'eu'.")
        host = "api.eu.lever.co" if region == "eu" else "api.lever.co"
        return await retrieve_posting_pages(
            self._client,
            f"https://{host}/v0/postings/{slug}",
            self._page_size,
            self._max_pages,
            on_page,
        )
