from dataclasses import dataclass

from pydantic import BaseModel


@dataclass(frozen=True)
class AIRequest:
    prompt: str
    output_schema: type[BaseModel] | None = None
    image: bytes | None = None
    image_mime_type: str | None = None
    max_output_tokens: int = 2048
    temperature: float = 0.0
