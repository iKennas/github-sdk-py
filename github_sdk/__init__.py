"""github-sdk-py — async/sync GitHub REST client."""

from github_sdk.client import AsyncGitHubClient, GitHubClient
from github_sdk.errors import GitHubAPIError, GitHubRateLimitError

__all__ = [
    "GitHubClient",
    "AsyncGitHubClient",
    "GitHubAPIError",
    "GitHubRateLimitError",
]

__version__ = "0.1.0"
