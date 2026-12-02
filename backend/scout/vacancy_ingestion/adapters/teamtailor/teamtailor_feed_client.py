import httpx

from scout.vacancy_ingestion.adapters.teamtailor.teamtailor_feed_page_client import (
    request_teamtailor_feed_page,
)
from scout.vacancy_ingestion.adapters.teamtailor.teamtailor_feed_contracts import (
    TeamtailorFeedResult,
)
from scout.vacancy_ingestion.adapters.teamtailor.teamtailor_feed_parser import (
    NotTeamtailorFeedError,
)


class TeamtailorFeedClient:
    def __init__(self, client=None, page_size=100, max_pages=100) -> None:
        if page_size < 1 or max_pages < 1:
            raise ValueError("Teamtailor pagination limits must be positive.")
        self._client = client or httpx.AsyncClient(
            timeout=30.0,
            follow_redirects=True,
            max_redirects=5,
            headers={"Accept": "application/rss+xml, application/xml"},
        )
        self._owns_client = client is None
        self._page_size, self._max_pages = page_size, max_pages

    async def close(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def retrieve(self, careers_url, feed_url) -> TeamtailorFeedResult:
        return await self._retrieve(careers_url, feed_url)

    async def retrieve_stream(
        self, careers_url, feed_url, on_page
    ) -> TeamtailorFeedResult:
        return await self._retrieve(careers_url, feed_url, on_page)

    async def _retrieve(self, careers_url, feed_url, on_page=None):
        jobs, seen, title = [], set(), None
        for page in range(self._max_pages):
            try:
                result = await request_teamtailor_feed_page(
                    self._client,
                    careers_url,
                    feed_url,
                    page * self._page_size,
                    self._page_size,
                    jobs,
                    title,
                    bool(seen),
                )
            except NotTeamtailorFeedError as error:
                if seen:
                    return _partial(jobs, page, title, str(error))
                raise
            if isinstance(result, TeamtailorFeedResult):
                return result
            title = result.channel_title or title
            identifiers = [job.get("guid") for job in result.jobs]
            if any(
                not isinstance(item, str) or not item.strip() for item in identifiers
            ):
                return _partial(
                    jobs, page + 1, title, "Teamtailor vacancy has a missing GUID."
                )
            if len(set(identifiers)) != len(identifiers) or any(
                item in seen for item in identifiers
            ):
                return _partial(
                    jobs, page + 1, title, "Duplicate Teamtailor vacancy ID."
                )
            seen.update(identifiers)
            if on_page:
                await on_page(result.jobs, title)
            else:
                jobs.extend(result.jobs)
            if len(result.jobs) < self._page_size:
                return TeamtailorFeedResult(
                    "success" if seen else "empty", jobs, page + 1, True, None, title
                )
        return _partial(
            jobs,
            self._max_pages,
            title,
            "Teamtailor pagination reached its page limit.",
        )


def _partial(jobs, pages, title, detail):
    return TeamtailorFeedResult("partial", jobs, pages, False, detail, title)
