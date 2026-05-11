# Concurrent I/O in Python with asyncio

`asyncio` is the standard library's framework for concurrent I/O in Python. It is built around an event loop that interleaves the execution of many cooperatively-scheduled coroutines on a single thread. When one coroutine awaits a slow operation — a network read, a database query, a timer — the loop suspends it and runs another coroutine ready to make progress.

The key syntactic primitives are `async def`, which declares a coroutine function, and `await`, which suspends the current coroutine until the awaited operation completes. Concurrency is created by running multiple coroutines together, typically via `asyncio.gather` or `asyncio.TaskGroup`.

`asyncio` is well-suited to workloads that are dominated by waiting on the network: web servers, API clients, database drivers, scrapers. It is not a substitute for threads when the bottleneck is CPU work, because all coroutines share a single thread and the global interpreter lock; CPU-bound work blocks the entire event loop. The right tool there is a process pool or, in newer Python releases, free-threaded interpreters.

A common pitfall is calling synchronous, blocking library code from inside an async function. The function will run, but the event loop will stall for the duration of the blocking call, defeating the concurrency model entirely. The fix is to either use an async-aware library or offload the blocking call with `asyncio.to_thread`.
