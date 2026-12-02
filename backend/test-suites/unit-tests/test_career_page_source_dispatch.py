import asyncio
from uuid import uuid4

from scout.vacancy_ingestion import career_page_source_dispatch as module


def test_ats_delegation_does_not_mark_generic_inventory_complete(monkeypatch):
    captured = {}

    def finish(factory, run_id, outcome, detail, complete=False):
        captured["complete"] = complete
        return {"outcome": outcome}

    class ExtractionService:
        def __init__(self, factory, adapter_factories):
            pass

        async def extract_source(self, source_id, batch_id, batch_source_id):
            return {"outcome": "success"}

    monkeypatch.setattr(module, "finish_crawl_run", finish)
    monkeypatch.setattr(
        "scout.vacancy_ingestion.source_extraction_service.SourceExtractionService",
        ExtractionService,
    )
    result = asyncio.run(
        module.dispatch_existing_source(
            lambda: None,
            None,
            {"id": uuid4(), "adapter_key": "greenhouse"},
            uuid4(),
            None,
            None,
        )
    )

    assert result == {"outcome": "success"}
    assert captured["complete"] is False
