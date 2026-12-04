from functools import lru_cache
from typing import Literal

from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Thungatha Scout API"
    app_env: str = "development"
    api_prefix: str = "/api/v1"
    scout_database_url: SecretStr | None = None
    scout_supabase_url: str | None = None
    scout_supabase_publishable_key: SecretStr | None = None
    scout_admin_email: str | None = None
    scout_export_api_key: SecretStr | None = None

    ai_enabled: bool = False
    ai_enabled_providers: str = Field(
        default="", validation_alias="AI_ENABLED_PROVIDERS"
    )
    ai_primary_provider: Literal["ollama", "gemini", "groq"] = Field(
        default="ollama",
        validation_alias=AliasChoices(
            "AI_PROVIDER", "AI_DEFAULT_PROVIDER", "AI_PRIMARY_PROVIDER"
        ),
    )
    ai_fallback_enabled: bool = True
    ai_timeout_seconds: int = Field(default=30, ge=1, le=120)
    ai_max_concurrency: int = Field(default=4, ge=1, le=20)
    ai_max_retries: int = Field(default=1, ge=0, le=3)
    ai_retry_backoff_seconds: float = Field(default=0.5, ge=0.1, le=5)
    ai_max_output_tokens: int = Field(default=2048, ge=128, le=8192)
    ai_max_input_characters: int = Field(default=30000, ge=1000, le=100000)
    ai_max_image_bytes: int = Field(default=5000000, ge=100000, le=20000000)
    ai_cache_max_entries: int = Field(default=10000, ge=100, le=100000)
    ai_vision_models: str = ""
    ollama_local_enabled: bool = False
    ollama_local_base_url: str = "http://127.0.0.1:11434"
    ollama_local_model: str | None = None
    gemini_enabled: bool = Field(default=False, validation_alias="GEMINI_ENABLED")
    gemini_api_key: SecretStr | None = None
    gemini_model: str | None = None
    groq_enabled: bool = Field(default=False, validation_alias="GROQ_ENABLED")
    groq_api_key: SecretStr | None = None
    groq_model: str | None = None

    crawler_enabled: bool = False
    crawler_max_concurrency: int = Field(default=3, ge=1, le=10)
    crawler_max_requests_per_run: int = Field(default=100, ge=1, le=1000)
    crawler_max_depth: int = Field(default=2, ge=0, le=5)
    crawler_request_timeout_seconds: int = Field(default=30, ge=1, le=120)
    crawler_max_response_bytes: int = Field(default=2000000, ge=10000, le=10000000)
    crawler_respect_robots_txt: bool = True
    crawler_browser_fallback_enabled: bool = False

    extraction_batch_concurrency: int = Field(default=3, ge=1, le=10)
    extraction_adapter_concurrency: int = Field(default=1, ge=1, le=5)
    extraction_persistence_chunk_size: int = Field(default=50, ge=1, le=500)
    extraction_heartbeat_seconds: int = Field(default=15, ge=5, le=60)
    extraction_request_timeout_seconds: int = Field(default=60, ge=5, le=300)
    extraction_retry_attempts: int = Field(default=1, ge=0, le=2)
    extraction_retry_backoff_seconds: float = Field(default=1.0, ge=0.1, le=10)
    extraction_stale_after_seconds: int = Field(default=90, ge=30, le=600)
    extraction_cancel_grace_seconds: int = Field(default=15, ge=1, le=60)
    extraction_shutdown_grace_seconds: int = Field(default=90, ge=10, le=300)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
