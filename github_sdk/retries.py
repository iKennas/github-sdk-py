"""Retry helpers for transient HTTP failures."""

from __future__ import annotations

import time
from collections.abc import Callable

import httpx

RETRYABLE_STATUS = {408, 429, 500, 502, 503, 504}


def with_retries(
    fn: Callable[[], httpx.Response],
    *,
    max_attempts: int = 3,
    base_delay: float = 0.25,
) -> httpx.Response:
    last_exc: Exception | None = None
    for attempt in range(max_attempts):
        try:
            response = fn()
            if response.status_code not in RETRYABLE_STATUS:
                return response
            last_exc = httpx.HTTPStatusError(
                "retryable status",
                request=response.request,
                response=response,
            )
        except (httpx.TimeoutException, httpx.NetworkError) as exc:
            last_exc = exc
        if attempt < max_attempts - 1:
            time.sleep(base_delay * (2**attempt))
    if last_exc:
        raise last_exc
    raise RuntimeError("retry loop exited without response")


async def with_retries_async(
    fn: Callable[[], httpx.Response],
    *,
    max_attempts: int = 3,
    base_delay: float = 0.25,
) -> httpx.Response:
    import asyncio

    last_exc: Exception | None = None
    for attempt in range(max_attempts):
        try:
            response = await fn()
            if response.status_code not in RETRYABLE_STATUS:
                return response
            last_exc = httpx.HTTPStatusError(
                "retryable status",
                request=response.request,
                response=response,
            )
        except (httpx.TimeoutException, httpx.NetworkError) as exc:
            last_exc = exc
        if attempt < max_attempts - 1:
            await asyncio.sleep(base_delay * (2**attempt))
    if last_exc:
        raise last_exc
    raise RuntimeError("retry loop exited without response")
