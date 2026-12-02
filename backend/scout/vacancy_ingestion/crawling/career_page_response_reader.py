from crawlee.crawlers import HttpCrawlingContext


async def read_bounded_body(
    context: HttpCrawlingContext, maximum: int
) -> tuple[bytes, bool]:
    declared = context.http_response.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > maximum:
        return b"", True
    body = bytearray()
    async for chunk in context.http_response.read_stream():
        if len(body) + len(chunk) > maximum:
            return b"", True
        body.extend(chunk)
    return bytes(body), False
