"""Middleware and dependencies for the farm-RAG FastAPI service.

Provides:
  - RateLimiter   – In-memory sliding-window rate limiter (per IP per path).
  - require_api_key – FastAPI ``Depends`` guard for ``/ask`` (the LLM endpoint).
  - RequestIDMiddleware – Pure-ASGI middleware that injects ``X-Request-Id``.

All implementations use only Python stdlib.
"""

from __future__ import annotations

import hmac
import logging
import os
import time
import uuid
from collections import defaultdict, deque
from typing import Callable

from fastapi import HTTPException, Request, status

from service.logging_config import request_id_var

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Rate limiter
# ---------------------------------------------------------------------------

class RateLimiter:
    """In-memory sliding-window rate limiter keyed by ``ip:path``.

    Limits are defined per URL path.  Paths not listed in ``_limits`` are
    considered unlimited.  Expired timestamps are lazily pruned on every
    call to ``check()``.
    """

    def __init__(self) -> None:
        # {bucket_key: deque[monotonic_timestamp]}
        self._windows: dict[str, deque[float]] = defaultdict(deque)
        self._limits: dict[str, int] = {
            "/ask": 10,
        }

    # -- public API ---------------------------------------------------------

    def check(self, request: Request) -> None:
        """Inspect the request; raise ``429 Too Many Requests`` if over limit."""
        path = request.url.path
        limit = self._limits.get(path)
        if limit is None:
            return  # unlimited path

        bucket_key = _bucket_key(request)
        now = time.monotonic()
        window_sec = 60.0

        bucket = self._windows[bucket_key]

        # Prune expired entries.
        while bucket and bucket[0] <= now - window_sec:
            bucket.popleft()

        if len(bucket) >= limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Try again later.",
            )

        bucket.append(now)


def _bucket_key(request: Request) -> str:
    """Return a stable key for the client IP + URL path."""
    ip = (
        request.client.host
        if request.client
        else request.headers.get("x-forwarded-for", "unknown")
    )
    return f"{ip}:{request.url.path}"


# Module-level singleton so all endpoints share the same window state.
rate_limiter = RateLimiter()

# ---------------------------------------------------------------------------
# API-key authentication  (FastAPI dependency)
# ---------------------------------------------------------------------------

async def require_api_key(request: Request) -> None:
    """FastAPI dependency that guards endpoints with an ``X-API-Key`` header.

    Reads the expected key from the ``API_KEY`` environment variable.
    When ``API_KEY`` is empty or unset, authentication is **skipped**
    (development mode).
    """
    expected: str = os.getenv("API_KEY", "")
    if not expected:
        logger.warning("API_KEY not set — auth is DISABLED (dev mode)")
        return  # dev mode: no key required

    provided: str = request.headers.get("X-API-Key", "")
    if not provided or not hmac.compare_digest(expected, provided):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid API key.",
            headers={"WWW-Authenticate": "Bearer"},
        )

# ---------------------------------------------------------------------------
# Request-ID  (pure ASGI middleware)
# ---------------------------------------------------------------------------

class RequestIDMiddleware:
    """ASGI middleware that ensures every request has a unique ``X-Request-Id``.

    - Reads the ``X-Request-Id`` header from the client if present.
    - Otherwise generates a UUID4.
    - Stores the value in a ``contextvars.ContextVar`` so that log entries
      produced during the request lifecycle carry the same ID.
    - Echoes the ID back in the response ``X-Request-Id`` header.
    """

    def __init__(self, app: Callable) -> None:
        self.app = app

    async def __call__(self, scope: dict, receive: Callable, send: Callable) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        # Extract or generate an ID.
        request_id: str | None = None
        for name, value in scope.get("headers", []):
            if name == b"x-request-id":
                request_id = value.decode("ascii", errors="replace")
                break
        if not request_id:
            request_id = str(uuid.uuid4())

        # Store in context var so log formatters can pick it up.
        token = request_id_var.set(request_id)

        original_send = send

        async def send_with_header(message: dict) -> None:
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                headers.append((b"X-Request-Id", request_id.encode("ascii")))
                message["headers"] = headers
            await original_send(message)

        try:
            await self.app(scope, receive, send_with_header)
        finally:
            request_id_var.reset(token)
