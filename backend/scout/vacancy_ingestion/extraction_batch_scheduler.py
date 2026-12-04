import asyncio
from collections.abc import Awaitable, Callable

from scout.vacancy_ingestion.extraction_scheduler_state import state_or_stop


class BatchCancellationTimeout(TimeoutError):
    """Raised when active sources do not stop within the cancellation grace period."""


class BatchSourceScheduler:
    def __init__(
        self, concurrency: int, adapter_limit: int, cancellation_grace: float = 15
    ) -> None:
        self._concurrency = concurrency
        self._adapter_limit = adapter_limit
        self._cancellation_grace = cancellation_grace

    async def execute(
        self,
        pending: list[dict],
        stopping: asyncio.Event,
        state: Callable[[], str],
        extract: Callable[[dict], Awaitable[None]],
    ) -> None:
        active: dict[asyncio.Task, str] = {}
        counts: dict[str, int] = {}
        try:
            await self._schedule(pending, active, counts, stopping, state, extract)
        except BaseException:
            await self._cancel_active(active)
            raise

    async def _cancel_active(self, active: dict[asyncio.Task, str]) -> None:
        tasks = list(active)
        for task in tasks:
            task.cancel()
        if not tasks:
            return
        _, pending = await asyncio.wait(tasks, timeout=self._cancellation_grace)
        for task in pending:
            task.add_done_callback(self._consume_result)
        active.clear()
        if pending:
            raise BatchCancellationTimeout(
                f"{len(pending)} source task(s) ignored cancellation."
            )

    @staticmethod
    def _consume_result(task: asyncio.Task) -> None:
        if not task.cancelled():
            task.exception()

    async def _schedule(self, pending, active, counts, stopping, state, extract):
        while pending or active:
            current = await state_or_stop(state, stopping)
            if stopping.is_set() or current == "cancel_requested":
                await self._cancel_active(active)
                return
            scheduling = current == "running"
            while scheduling and len(active) < self._concurrency:
                source = self._next(pending, counts)
                if source is None:
                    break
                adapter = source["adapter_key"]
                counts[adapter] = counts.get(adapter, 0) + 1
                active[asyncio.create_task(extract(source))] = adapter
            if not active:
                break
            done, _ = await asyncio.wait(
                active, timeout=1, return_when=asyncio.FIRST_COMPLETED
            )
            for task in done:
                counts[active.pop(task)] -= 1
                await task

    def _next(self, pending: list[dict], counts: dict[str, int]) -> dict | None:
        index = next(
            (
                i
                for i, item in enumerate(pending)
                if counts.get(item["adapter_key"], 0) < self._adapter_limit
            ),
            None,
        )
        return pending.pop(index) if index is not None else None
