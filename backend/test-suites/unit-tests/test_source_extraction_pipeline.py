from contextlib import nullcontext
from uuid import uuid4

from scout.vacancy_ingestion import source_extraction_pipeline as pipeline


class _Connection:
    def transaction(self):
        return nullcontext()


def test_writer_policy_is_shared_by_onboarding_and_recurring(monkeypatch):
    captured = []

    class Writer:
        def __init__(self, *args, **kwargs):
            captured.append(kwargs["insert_only"])

    monkeypatch.setattr(pipeline, "VacancyChunkWriter", Writer)
    monkeypatch.setattr(
        pipeline,
        "get_settings",
        lambda: type("Settings", (), {"extraction_persistence_chunk_size": 20})(),
    )

    pipeline.create_vacancy_writer(None, {}, uuid4(), uuid4(), None)
    pipeline.create_vacancy_writer(None, {}, uuid4(), uuid4(), uuid4())

    assert captured == [False, True]


def test_shared_finalizer_applies_mode_specific_reconciliation(monkeypatch):
    captured = {}

    class Writer:
        insert_only = True
        received = 4
        inserted = 2
        updated = 0
        unchanged = 2
        excluded_freshness = 0

        def diagnostics(self):
            return {"writer": "shared"}

    class Runs:
        def __init__(self, connection):
            pass

        def finish(self, *args, **kwargs):
            captured.update(kwargs)
            captured["args"] = args
            return {"outcome": args[1]}

    monkeypatch.setattr(pipeline, "ExtractionRunRepository", Runs)
    result = pipeline.finish_vacancy_run(
        _Connection(),
        uuid4(),
        "success",
        Writer(),
        True,
        None,
        {"retrieval": {"pages": 3}},
    )

    assert result == {"outcome": "success"}
    assert captured["reconcile_missing"] is False
    assert captured["diagnostics"] == {"writer": "shared", "retrieval": {"pages": 3}}


def test_shared_finalizer_preserves_onboarding_reconciliation(monkeypatch):
    captured = {}

    class Writer:
        insert_only = False
        received = inserted = updated = unchanged = excluded_freshness = 0

        def diagnostics(self):
            return {}

    class Runs:
        def __init__(self, connection):
            pass

        def finish(self, *args, **kwargs):
            captured.update(kwargs)
            return {}

    monkeypatch.setattr(pipeline, "ExtractionRunRepository", Runs)
    pipeline.finish_vacancy_run(_Connection(), uuid4(), "success", Writer(), True, None)

    assert captured["reconcile_missing"] is True
