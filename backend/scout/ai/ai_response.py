from dataclasses import dataclass

from pydantic import BaseModel


@dataclass(frozen=True)
class AIResponse:
    text: str
    provider: str
    model: str
    structured_output: BaseModel | None = None
    usage: dict[str, int] | None = None
    latency_ms: int = 0
    fallback_used: bool = False
    retry_count: int = 0
