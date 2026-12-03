import re


_SECRET_QUERY = re.compile(
    r"(?i)([?&](?:access_token|token|api_key|key|secret|password|authorization|"
    r"signature)=)[^&#]*"
)
_AUTH_VALUE = re.compile(r"(?i)(bearer|basic)\s+[^\s,;]+")


def safe_exception_detail(error: Exception, limit: int = 1000) -> str:
    detail = str(error)
    detail = _AUTH_VALUE.sub(r"\1 [REDACTED]", detail)
    detail = _SECRET_QUERY.sub(r"\1[REDACTED]", detail)
    return f"{type(error).__name__}: {detail}"[:limit]


import logging
import traceback
from uuid import UUID


logger = logging.getLogger(__name__)


def log_batch_source_failure(batch_id: UUID, source: dict, error: Exception) -> str:
    detail = safe_exception_detail(error)
    logger.error(
        "Batch source extraction failed: batch_id=%s source_id=%s "
        "adapter_key=%s error=%s\n%s",
        batch_id,
        source["id"],
        source.get("adapter_key", "unknown"),
        detail,
        "".join(traceback.format_tb(error.__traceback__)),
    )
    return detail
