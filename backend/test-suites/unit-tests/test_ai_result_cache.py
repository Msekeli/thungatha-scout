from pydantic import BaseModel

from scout.ai.ai_cache import InMemoryAIResultCache


class ExampleResult(BaseModel):
    label: str


def test_memory_cache_returns_validated_typed_result() -> None:
    cache = InMemoryAIResultCache()
    cache.set("task-key", "prompt-v1", ExampleResult(label="verified"))
    result = cache.get("task-key", ExampleResult)
    assert result == ExampleResult(label="verified")


def test_memory_cache_evicts_least_recently_used_entry() -> None:
    cache = InMemoryAIResultCache(max_entries=2)
    cache.set("first", "v1", ExampleResult(label="first"))
    cache.set("second", "v1", ExampleResult(label="second"))
    cache.get("first", ExampleResult)
    cache.set("third", "v1", ExampleResult(label="third"))
    assert cache.get("first", ExampleResult) is not None
    assert cache.get("second", ExampleResult) is None


def test_memory_cache_rejects_wrong_result_schema() -> None:
    cache = InMemoryAIResultCache()
    cache.set("shared-key", "v1", ExampleResult(label="value"))

    class OtherResult(BaseModel):
        required_value: int

    assert cache.get("shared-key", OtherResult) is None
