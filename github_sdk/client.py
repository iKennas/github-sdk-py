"""Sync and async GitHub REST clients."""

from __future__ import annotations

from typing import Any

import httpx

from github_sdk.errors import GitHubAPIError, GitHubRateLimitError
from github_sdk.pagination import AsyncPageIterator, PageIterator, api_path_from_url
from github_sdk.retries import with_retries, with_retries_async

DEFAULT_BASE = "https://api.github.com"
DEFAULT_HEADERS = {
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}


class GitHubClient:
    def __init__(
        self,
        token: str | None = None,
        *,
        base_url: str = DEFAULT_BASE,
        timeout: float = 30.0,
        max_retries: int = 3,
    ) -> None:
        headers = dict(DEFAULT_HEADERS)
        if token:
            headers["Authorization"] = f"Bearer {token}"
        self._client = httpx.Client(base_url=base_url, headers=headers, timeout=timeout)
        self._max_retries = max_retries

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> GitHubClient:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
    ) -> httpx.Response:
        def do_request() -> httpx.Response:
            return self._client.request(method, path, params=params, json=json)

        response = with_retries(do_request, max_attempts=self._max_retries)
        self._raise_for_status(response)
        return response

    def _request_absolute(self, method: str, url: str) -> httpx.Response:
        path = api_path_from_url(url)

        def do_request() -> httpx.Response:
            return self._client.request(method, path)

        response = with_retries(do_request, max_attempts=self._max_retries)
        self._raise_for_status(response)
        return response

    def get_user(self, username: str) -> dict[str, Any]:
        return self._request("GET", f"/users/{username}").json()

    def list_repos(self, username: str, *, params: dict[str, Any] | None = None) -> PageIterator:
        merged = {"type": "owner", **(params or {})}
        return PageIterator(self, f"/users/{username}/repos", params=merged)

    def _raise_for_status(self, response: httpx.Response) -> None:
        if response.status_code < 400:
            return
        message = _error_message(response)
        if response.status_code == 403 and "rate limit" in message.lower():
            reset = response.headers.get("X-RateLimit-Reset")
            raise GitHubRateLimitError(
                reset_at=int(reset) if reset else None,
                url=str(response.url),
            )
        raise GitHubAPIError(response.status_code, message, url=str(response.url))


class AsyncGitHubClient:
    def __init__(
        self,
        token: str | None = None,
        *,
        base_url: str = DEFAULT_BASE,
        timeout: float = 30.0,
        max_retries: int = 3,
    ) -> None:
        headers = dict(DEFAULT_HEADERS)
        if token:
            headers["Authorization"] = f"Bearer {token}"
        self._client = httpx.AsyncClient(base_url=base_url, headers=headers, timeout=timeout)
        self._max_retries = max_retries

    async def aclose(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> AsyncGitHubClient:
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.aclose()

    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
    ) -> httpx.Response:
        async def do_request() -> httpx.Response:
            return await self._client.request(method, path, params=params, json=json)

        response = await with_retries_async(do_request, max_attempts=self._max_retries)
        self._raise_for_status(response)
        return response

    async def _request_absolute(self, method: str, url: str) -> httpx.Response:
        path = api_path_from_url(url)

        async def do_request() -> httpx.Response:
            return await self._client.request(method, path)

        response = await with_retries_async(do_request, max_attempts=self._max_retries)
        self._raise_for_status(response)
        return response

    async def get_user(self, username: str) -> dict[str, Any]:
        response = await self._request("GET", f"/users/{username}")
        return response.json()

    async def list_repos(
        self, username: str, *, params: dict[str, Any] | None = None
    ) -> AsyncPageIterator:
        merged = {"type": "owner", **(params or {})}
        return AsyncPageIterator(self, f"/users/{username}/repos", params=merged)

    def _raise_for_status(self, response: httpx.Response) -> None:
        if response.status_code < 400:
            return
        message = _error_message(response)
        if response.status_code == 403 and "rate limit" in message.lower():
            reset = response.headers.get("X-RateLimit-Reset")
            raise GitHubRateLimitError(
                reset_at=int(reset) if reset else None,
                url=str(response.url),
            )
        raise GitHubAPIError(response.status_code, message, url=str(response.url))


def _error_message(response: httpx.Response) -> str:
    try:
        payload = response.json()
        if isinstance(payload, dict):
            msg = payload.get("message")
            if isinstance(msg, str):
                return msg
    except Exception:
        pass
    return response.text or response.reason_phrase
