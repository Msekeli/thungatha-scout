def register_failure_handlers(crawler, failed, skipped):
    @crawler.failed_request_handler
    async def handle_failure(context, error):
        failed.append(context.request.url)

    @crawler.on_skipped_request
    async def handle_skipped(request):
        skipped.append(request.url)
