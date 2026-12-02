CREATE TABLE IF NOT EXISTS ai_enrichment_cache (
    content_hash TEXT PRIMARY KEY,
    prompt_version TEXT NOT NULL,
    structured_content JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
