import asyncio
from inspect import isawaitable


async def state_or_stop(state, stopping):
    if stopping.is_set():
        return None
    current = state()
    if not isawaitable(current):
        return current
    state_task = asyncio.create_task(current)
    stop_task = asyncio.create_task(stopping.wait())
    done, _ = await asyncio.wait(
        (state_task, stop_task), return_when=asyncio.FIRST_COMPLETED
    )
    if stop_task in done:
        state_task.cancel()
        await asyncio.gather(state_task, return_exceptions=True)
        return None
    stop_task.cancel()
    await asyncio.gather(stop_task, return_exceptions=True)
    return state_task.result()
