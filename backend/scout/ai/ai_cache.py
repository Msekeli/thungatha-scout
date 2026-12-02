from collections import OrderedDict
from threading import RLock
from typing import Protocol, TypeVar

from pydantic import BaseModel


TResult = TypeVar("TResult", bound=BaseModel)


class AIResultCache(Protocol):
    def get(self, key: str, result_type: type[TResult]) -> TResult | None: ...

    def set(self, key: str, prompt_version: str, result: BaseModel) -> None: ...


class InMemoryAIResultCache:
    def __init__(self, max_entries: int = 128) -> None:
        if max_entries < 1:
            raise ValueError("max_entries must be positive")
        self._entries: OrderedDict[str, str] = OrderedDict()
        self._lock = RLock()
        self._max_entries = max_entries

    def get(self, key: str, result_type: type[BaseModel]) -> BaseModel | None:
        with self._lock:
            payload = self._entries.get(key)
            if payload is None:
                return None
            try:
                result = result_type.model_validate_json(payload)
            except ValueError:
                del self._entries[key]
                return None
            self._entries.move_to_end(key)
            return result

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()

    def set(self, key: str, prompt_version: str, result: BaseModel) -> None:
        del prompt_version
        with self._lock:
            self._entries[key] = result.model_dump_json()
            self._entries.move_to_end(key)
            while len(self._entries) > self._max_entries:
                self._entries.popitem(last=False)
