# github-sdk-py

A small, readable GitHub REST API client for Python with both sync and async interfaces. Built on `httpx`, with automatic pagination via `Link` headers and retries for transient failures.

## Features

- Sync (`GitHubClient`) and async (`AsyncGitHubClient`) APIs
- Bearer token authentication
- Paginated list endpoints as iterators
- Exponential backoff retries on 408/429/5xx and network errors
- Typed error types for API and rate-limit failures

## Install

```bash
pip install -e .
pip install -e ".[dev]"   # tests
```

## Usage

```python
from github_sdk import GitHubClient, AsyncGitHubClient

# Sync
with GitHubClient(token="ghp_...") as gh:
    user = gh.get_user("octocat")
    for repo in gh.list_repos("octocat"):
        print(repo["name"])

# Async
import asyncio

async def main():
    async with AsyncGitHubClient() as gh:
        user = await gh.get_user("octocat")
        async for repo in await gh.list_repos("octocat"):
            print(repo["name"])

asyncio.run(main())
```

## Tests

```bash
pytest
```

Tests use `respx` to mock `httpx` responses — no live API calls.

## License

MIT
