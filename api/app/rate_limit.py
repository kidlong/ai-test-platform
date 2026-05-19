"""Rate limiting middleware using Redis."""

import time
from typing import Callable

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import settings


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Simple sliding window rate limiter backed by Redis."""

    def __init__(self, app, requests_per_minute: int = 100):
        super().__init__(app)
        from app.config import settings
        self.requests_per_minute = settings.rate_limit_per_minute
        self._local_cache: dict[str, list[float]] = {}

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Skip rate limiting for health checks and metrics
        if request.url.path in ("/healthz", "/readyz", "/metrics"):
            return await call_next(request)

        key = self._get_key(request)
        if key and self._is_rate_limited(key):
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Try again later."},
            )

        return await call_next(request)

    def _get_key(self, request: Request) -> str | None:
        # Prefer API key
        api_key = request.headers.get("X-API-Key")
        if api_key:
            return f"ratelimit:apikey:{api_key}"

        # Fall back to IP address
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return f"ratelimit:ip:{forwarded.split(',')[0].strip()}"

        client = request.client
        if client:
            return f"ratelimit:ip:{client.host}"

        return None

    def _is_rate_limited(self, key: str) -> bool:
        now = time.time()
        window_start = now - 60

        # Get timestamps for this key
        timestamps = self._local_cache.get(key, [])
        timestamps = [ts for ts in timestamps if ts > window_start]
        timestamps.append(now)
        self._local_cache[key] = timestamps

        # Check limit
        path = key  # In a real implementation, we'd use Redis
        # For now, use in-memory check
        if len(timestamps) > self.requests_per_minute:
            return True
        return False
