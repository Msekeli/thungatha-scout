from types import SimpleNamespace

from scout.vacancy_ingestion.crawling import career_page_ai_extraction as module


def test_ai_is_not_called_when_disabled(monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("AI must remain disabled")

    monkeypatch.setattr(module, "execute_ai_request", fail)
    settings = SimpleNamespace(ai_enabled=False)
    assert (
        module.extract_vacancies_with_ai(
            '<a href="/jobs/1">Engineer</a>', "https://example.com", settings
        )
        == []
    )


def test_ai_output_must_match_source_link_and_exact_page_evidence(monkeypatch):
    job = SimpleNamespace(
        url="https://example.com/jobs/1",
        title="Software Engineer",
        location="Cape Town",
        description="Build systems",
        evidence="Software Engineer based in Cape Town",
    )
    structured = SimpleNamespace(vacancies=[job])
    monkeypatch.setattr(
        module,
        "execute_ai_request",
        lambda *args, **kwargs: SimpleNamespace(
            structured_output=structured, provider="test", model="test-model"
        ),
    )
    settings = SimpleNamespace(ai_enabled=True)
    html = """
    <body>
      <article>Software Engineer based in Cape Town
        <a href="/jobs/1">View role</a>
      </article>
    </body>
    """
    jobs = module.extract_vacancies_with_ai(
        html, "https://example.com/careers", settings
    )
    assert len(jobs) == 1
    assert jobs[0].location_text == "Cape Town"
    assert jobs[0].description is None
    assert jobs[0].raw_payload["extraction_method"] == "ai_page_interpretation"


def test_ai_cannot_invent_a_job_url(monkeypatch):
    job = SimpleNamespace(
        url="https://example.com/jobs/fake",
        title="Software Engineer",
        location=None,
        description=None,
        evidence="Software Engineer is an open role",
    )
    monkeypatch.setattr(
        module,
        "execute_ai_request",
        lambda *args, **kwargs: SimpleNamespace(
            structured_output=SimpleNamespace(vacancies=[job]),
            provider="test",
            model="test-model",
        ),
    )
    html = """
    <body>Software Engineer is an open role
      <a href="/jobs/1">View role</a>
    </body>
    """
    jobs = module.extract_vacancies_with_ai(
        html,
        "https://example.com/careers",
        SimpleNamespace(ai_enabled=True),
    )
    assert jobs == []
