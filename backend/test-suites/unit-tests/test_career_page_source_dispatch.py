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


def test_included_batch_ats_delegation_is_not_a_complete_inventory(monkeypatch):
    captured = {}

    class ConnectionContext:
        def __enter__(self):
            return object()

        def __exit__(self, *args):
            return False

    def finish(factory, run_id, outcome, detail, complete=False):
        captured["complete"] = complete

    monkeypatch.setattr(module, "finish_crawl_run", finish)
    monkeypatch.setattr(
        module.ExtractionBatchRepository,
        "get",
        lambda repository, batch_id: {
            "source_snapshot": [{"id": str(source_id)}]
        },
    )
    source_id = uuid4()
    result = asyncio.run(
        module.dispatch_existing_source(
            ConnectionContext,
            None,
            {"id": source_id, "adapter_key": "greenhouse"},
            uuid4(),
            uuid4(),
            uuid4(),
        )
    )

    assert result["outcome"] == "success"
    assert result["complete"] is False
    assert captured["complete"] is False
