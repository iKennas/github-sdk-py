"""GitHub API errors."""


class GitHubAPIError(Exception):
    def __init__(self, status_code: int, message: str, *, url: str | None = None) -> None:
        self.status_code = status_code
        self.message = message
        self.url = url
        super().__init__(f"HTTP {status_code}: {message}")


class GitHubRateLimitError(GitHubAPIError):
    def __init__(self, reset_at: int | None = None, **kwargs: object) -> None:
        super().__init__(403, "rate limit exceeded", **kwargs)  # type: ignore[arg-type]
        self.reset_at = reset_at
