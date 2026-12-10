from scout.vacancy_ingestion.crawling.career_page_crawler_handlers import (
    register_failure_handlers,
)


class FakeCrawler:
    def failed_request_handler(self, callback):
        self.failed = callback
        return callback

    def on_skipped_request(self, callback):
        self.skipped = callback
        return callback


def test_skipped_callback_accepts_crawlee_url_and_reason():
    crawler = FakeCrawler()
    failed, skipped = [], []
    register_failure_handlers(crawler, failed, skipped)

    import asyncio

    asyncio.run(crawler.skipped("https://example.com/blocked", "robots_txt"))

    assert skipped == ["https://example.com/blocked"]
