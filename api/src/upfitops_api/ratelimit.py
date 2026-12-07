"""Per-IP rate limits, kept in memory.

Like the websocket connection set, this works because the API runs as a
single instance. With several instances each would count on its own, and the
counts would need to move to a shared store such as Redis.

Each limit is a FastAPI dependency, so it runs before the route's other
dependencies (auth included) and a flood of requests never reaches the
database.
"""

import math
import threading
import time
from collections import deque
from collections.abc import Callable

from fastapi import Request

from upfitops_api.config import get_settings
from upfitops_api.errors import ApiError, ErrorCode


def client_ip(request: Request) -> str:
    """The caller's IP address.

    Behind a proxy, every request arrives from the proxy's address, so the
    real one comes from a header the edge sets. X-Forwarded-For isn't used:
    proxies append to whatever the client sent, so its first entry can be made
    up, and which entry is real depends on how many proxies sit in front.
    Cloudflare's CF-Connecting-IP is overwritten at the edge, so a client can't
    choose it. The header is only read when configured, since without that
    edge in front anyone could send it.
    """
    header = get_settings().client_ip_header
    if header:
        value = request.headers.get(header, "").strip()
        if value:
            return value
    return request.client.host if request.client else "unknown"


class SlidingWindow:
    """Allows `limit` hits per key in any `window`-second stretch."""

    def __init__(self, limit: int, window: float, clock: Callable[[], float] = time.monotonic):
        self.limit = limit
        self.window = window
        self.clock = clock
        self.hits: dict[str, deque[float]] = {}
        # Sync routes run in a thread pool, so two requests can count at once.
        self.lock = threading.Lock()

    def hit(self, key: str) -> float:
        """Counts a hit and returns 0, or, when over the limit, the seconds to wait."""
        now = self.clock()
        with self.lock:
            stamps = self.hits.setdefault(key, deque())
            while stamps and stamps[0] <= now - self.window:
                stamps.popleft()
            if len(stamps) >= self.limit:
                return stamps[0] + self.window - now
            stamps.append(now)
            if len(self.hits) > 10_000:
                self._forget_idle(now)
            return 0.0

    def _forget_idle(self, now: float) -> None:
        # Keeps memory flat when many different addresses pass through.
        idle = [k for k, s in self.hits.items() if not s or s[-1] <= now - self.window]
        for key in idle:
            del self.hits[key]

    def clear(self) -> None:
        with self.lock:
            self.hits.clear()


class RateLimit:
    """A dependency that answers 429 `rate_limited` once an IP goes over the limit."""

    def __init__(self, limit: int, window: float = 60) -> None:
        self.counter = SlidingWindow(limit, window)

    def __call__(self, request: Request) -> None:
        wait = self.counter.hit(client_ip(request))
        if wait > 0:
            seconds = max(1, math.ceil(wait))
            raise ApiError(
                429,
                ErrorCode.RATE_LIMITED,
                f"That's a lot of requests in a short time. Try again in {seconds} s.",
                headers={"Retry-After": str(seconds)},
            )


# Writes are where abuse would cost something (database rows, live pushes to
# every open board), so they get the tightest budget. VIN lookups call NHTSA, a
# free public service, so they get their own. Reads stay unlimited: a busy board
# refetches after every change it hears about, and reads only cost a query.
demo_login_limit = RateLimit(limit=10)
write_limit = RateLimit(limit=30)
vin_limit = RateLimit(limit=10)
# The nightly reset needs one call (plus retries while Render wakes up).
admin_limit = RateLimit(limit=5)

ALL_LIMITS = (demo_login_limit, write_limit, vin_limit, admin_limit)
