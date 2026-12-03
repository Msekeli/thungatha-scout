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
