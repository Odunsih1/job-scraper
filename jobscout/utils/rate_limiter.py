from __future__ import annotations

import asyncio
import time


class DomainRateLimiter:
    def __init__(self, interval: float = 0.25) -> None:
        self.interval = interval
        self._last: dict[str, float] = {}
        self._lock = asyncio.Lock()

    async def wait(self, domain: str) -> None:
        async with self._lock:
            delay = self.interval - (time.monotonic() - self._last.get(domain, 0))
            if delay > 0:
                await asyncio.sleep(delay)
            self._last[domain] = time.monotonic()
