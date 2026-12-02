from types import SimpleNamespace

import pytest

from scout.ai.ai_execution_controls import (
    AIConcurrencyLimit,
    ai_execution_slot,
    generate_with_retries,
)
from scout.ai.ai_response import AIResponse

from scout.ai.ai_response import AIResponse


class FlakyProvider:
    name = "groq"

    def __init__(self, failures):
        self.failures = failures
        self.calls = 0

    def generate(self, request, settings):
        self.calls += 1
        if self.calls <= self.failures:
            raise TimeoutError()
        return AIResponse("ok", self.name, "test-model")


def test_transient_provider_failure_retries_before_return(monkeypatch):
    monkeypatch.setattr("scout.ai.ai_execution_controls.sleep", lambda _: None)
    provider = FlakyProvider(failures=1)
    settings = SimpleNamespace(ai_max_retries=1, ai_retry_backoff_seconds=0.1)
    response, retries = generate_with_retries(provider, object(), settings)
    assert response.text == "ok"
    assert retries == 1
    assert provider.calls == 2


def test_non_transient_failure_is_not_retried():
    provider = FlakyProvider(failures=1)
    provider.generate = lambda *_: (_ for _ in ()).throw(ValueError("invalid"))
    settings = SimpleNamespace(ai_max_retries=3, ai_retry_backoff_seconds=0.1)
    with pytest.raises(ValueError):
        generate_with_retries(provider, object(), settings)


def test_concurrency_limit_is_bounded():
    settings = SimpleNamespace(ai_max_concurrency=1, ai_timeout_seconds=0.01)
    with (
        ai_execution_slot(settings),
        pytest.raises(AIConcurrencyLimit),
        ai_execution_slot(settings),
    ):
        pass
