"""Link header pagination helpers."""

from __future__ import annotations

import re
from collections.abc import AsyncIterator, Iterator
from typing import Any
from urllib.parse import urlparse

_LINK_RE = re.compile(r'<([^>]+)>;\s*rel="([^"]+)"')


def parse_link_header(header: str | None) -> dict[str, str]:
    if not header:
        return {}
    links: dict[str, str] = {}
    for part in header.split(","):
        match = _LINK_RE.search(part.strip())
        if match:
            links[match.group(2)] = match.group(1)
    return links


def next_page_url(header: str | None) -> str | None:
    return parse_link_header(header).get("next")


class PageIterator:
    """Sync iterator over paginated GitHub list endpoints."""

    def __init__(self, client: Any, path: str, *, params: dict[str, Any] | None = None) -> None:
        self._client = client
        self._path = path
        self._params = dict(params or {})
        self._params.setdefault("per_page", 100)
        self._next_url: str | None = None
        self._started = False

    def __iter__(self) -> Iterator[dict[str, Any]]:
        return self._iterate()

    def _iterate(self) -> Iterator[dict[str, Any]]:
        url = self._next_url
        while True:
            if not self._started:
                response = self._client._request("GET", self._path, params=self._params)
                self._started = True
            else:
                if not url:
                    return
                response = self._client._request_absolute("GET", url)
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, list):
                raise TypeError("expected list response for pagination")
            for item in payload:
                yield item
            url = next_page_url(response.headers.get("Link"))
            self._next_url = url
            if not url:
                return


class AsyncPageIterator:
    """Async iterator over paginated GitHub list endpoints."""

    def __init__(self, client: Any, path: str, *, params: dict[str, Any] | None = None) -> None:
        self._client = client
        self._path = path
        self._params = dict(params or {})
        self._params.setdefault("per_page", 100)
        self._next_url: str | None = None
        self._started = False

    def __aiter__(self) -> AsyncIterator[dict[str, Any]]:
        return self._iterate()

    async def _iterate(self) -> AsyncIterator[dict[str, Any]]:
        url = self._next_url
        while True:
            if not self._started:
                response = await self._client._request("GET", self._path, params=self._params)
                self._started = True
            else:
                if not url:
                    return
                response = await self._client._request_absolute("GET", url)
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, list):
                raise TypeError("expected list response for pagination")
            for item in payload:
                yield item
            url = next_page_url(response.headers.get("Link"))
            self._next_url = url
            if not url:
                return


def api_path_from_url(url: str) -> str:
    parsed = urlparse(url)
    return parsed.path + (f"?{parsed.query}" if parsed.query else "")
