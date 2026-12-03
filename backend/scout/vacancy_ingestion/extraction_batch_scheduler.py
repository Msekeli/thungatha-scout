import asyncio
from collections.abc import Awaitable, Callable


class BatchSourceScheduler:
    def __init__(self, concurrency: int, adapter_limit: int) -> None:
        self._concurrency = concurrency
        self._adapter_limit = adapter_limit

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
            for task in active:
                task.cancel()
            await asyncio.gather(*active, return_exceptions=True)
            raise

    async def _schedule(self, pending, active, counts, stopping, state, extract):
        while pending or active:
            current = state()
            if stopping.is_set() or current == "cancel_requested":
                for task in active:
                    task.cancel()
                await asyncio.gather(*active, return_exceptions=True)
                active.clear()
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
