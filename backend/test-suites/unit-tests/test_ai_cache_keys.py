from scout.ai.ai_cache_keys import build_ai_cache_key


def test_cache_key_is_stable_for_identical_inputs() -> None:
    first = build_ai_cache_key("vacancy", "prompt-v1", "schema-v1", "description")
    second = build_ai_cache_key("vacancy", "prompt-v1", "schema-v1", "description")
    assert first == second


def test_cache_key_separates_tasks_and_contract_versions() -> None:
    baseline = build_ai_cache_key("vacancy", "prompt-v1", "schema-v1", "description")
    variants = (
        build_ai_cache_key("logo", "prompt-v1", "schema-v1", "description"),
        build_ai_cache_key("vacancy", "prompt-v2", "schema-v1", "description"),
        build_ai_cache_key("vacancy", "prompt-v1", "schema-v2", "description"),
        build_ai_cache_key(
            "vacancy", "prompt-v1", "schema-v1", "description", ("Damen",)
        ),
    )
    assert all(value != baseline for value in variants)


def test_cache_key_supports_binary_image_content() -> None:
    first = build_ai_cache_key(
        "logo", "prompt-v1", "schema-v1", b"image", ("damen", "image/png")
    )
    second = build_ai_cache_key(
        "logo", "prompt-v1", "schema-v1", b"image", ("damen", "image/jpeg")
    )
    assert first != second
