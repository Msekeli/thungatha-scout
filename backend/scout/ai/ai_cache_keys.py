import hashlib


def build_ai_cache_key(
    task: str,
    prompt_version: str,
    schema_version: str,
    content: str | bytes,
    context: tuple[str, ...] = (),
) -> str:
    digest = hashlib.sha256()
    fields = (task, prompt_version, schema_version, *context, content)
    for field in fields:
        value = field if isinstance(field, bytes) else field.encode("utf-8")
        digest.update(len(value).to_bytes(8, "big"))
        digest.update(value)
    return digest.hexdigest()
