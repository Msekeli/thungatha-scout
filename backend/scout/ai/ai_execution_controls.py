from contextlib import contextmanager
from threading import BoundedSemaphore, Lock
from time import sleep

_LIMITERS: dict[int, BoundedSemaphore] = {}
_LOCK = Lock()


class AIConcurrencyLimit(RuntimeError):
    pass


def _limiter(limit: int) -> BoundedSemaphore:
    with _LOCK:
        return _LIMITERS.setdefault(limit, BoundedSemaphore(limit))


@contextmanager
def ai_execution_slot(settings):
    limit = getattr(settings, "ai_max_concurrency", 4)
    timeout = getattr(settings, "ai_timeout_seconds", 30)
    semaphore = _limiter(limit)
    if not semaphore.acquire(timeout=timeout):
        raise AIConcurrencyLimit("AI concurrency limit reached")
    try:
        yield
    finally:
        semaphore.release()


def is_retryable(error: Exception) -> bool:
    response = getattr(error, "response", None)
    status = (
        getattr(error, "status_code", None)
        or getattr(error, "code", None)
        or getattr(response, "status_code", None)
    )
    try:
        status = int(status)
    except (TypeError, ValueError):
        status = None
    transient = isinstance(error, (TimeoutError, ConnectionError))
    transient = transient or any(
        word in type(error).__name__.lower() for word in ("timeout", "connection")
    )
    return transient or status in {408, 409, 425, 429, 500, 502, 503, 504}


def generate_with_retries(provider, request, settings):
    retries = getattr(settings, "ai_max_retries", 1)
    backoff = getattr(settings, "ai_retry_backoff_seconds", 0.5)
    for attempt in range(retries + 1):
        try:
            return provider.generate(request, settings), attempt
        except Exception as error:
            if not is_retryable(error) or attempt == retries:
                raise
            sleep(min(backoff * (2**attempt), 5))
