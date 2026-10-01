import httpx
import pytest
import respx

from github_sdk import AsyncGitHubClient, GitHubAPIError, GitHubClient, GitHubRateLimitError
from github_sdk.pagination import next_page_url, parse_link_header


@respx.mock
def test_get_user_sync() -> None:
    respx.get("https://api.github.com/users/octocat").mock(
        return_value=httpx.Response(200, json={"login": "octocat", "id": 1})
    )
    with GitHubClient() as client:
        user = client.get_user("octocat")
    assert user["login"] == "octocat"


@respx.mock
@pytest.mark.asyncio
async def test_get_user_async() -> None:
    respx.get("https://api.github.com/users/octocat").mock(
        return_value=httpx.Response(200, json={"login": "octocat", "id": 1})
    )
    async with AsyncGitHubClient() as client:
        user = await client.get_user("octocat")
    assert user["login"] == "octocat"


@respx.mock
def test_not_found_raises_api_error() -> None:
    respx.get("https://api.github.com/users/missing").mock(
        return_value=httpx.Response(404, json={"message": "Not Found"})
    )
    with GitHubClient() as client:
        with pytest.raises(GitHubAPIError) as exc:
            client.get_user("missing")
    assert exc.value.status_code == 404


@respx.mock
def test_rate_limit_error() -> None:
    respx.get("https://api.github.com/users/octocat").mock(
        return_value=httpx.Response(
            403,
            json={"message": "API rate limit exceeded"},
            headers={"X-RateLimit-Reset": "1700000000"},
        )
    )
    with GitHubClient() as client:
        with pytest.raises(GitHubRateLimitError) as exc:
            client.get_user("octocat")
    assert exc.value.reset_at == 1700000000


@respx.mock
def test_pagination_follows_link_header() -> None:
    page1 = httpx.Response(
        200,
        json=[{"name": "repo-a"}, {"name": "repo-b"}],
        headers={
            "Link": '<https://api.github.com/users/octocat/repos?page=2>; rel="next"'
        },
    )
    page2 = httpx.Response(200, json=[{"name": "repo-c"}])
    route = respx.get("https://api.github.com/users/octocat/repos").mock(side_effect=[page1, page2])

    with GitHubClient() as client:
        repos = list(client.list_repos("octocat", params={"per_page": 2}))

    assert repos == [{"name": "repo-a"}, {"name": "repo-b"}, {"name": "repo-c"}]
    assert route.call_count == 2


@respx.mock
def test_retries_on_server_error() -> None:
    route = respx.get("https://api.github.com/users/octocat").mock(
        side_effect=[
            httpx.Response(503, json={"message": "Unavailable"}),
            httpx.Response(200, json={"login": "octocat"}),
        ]
    )
    with GitHubClient(max_retries=3) as client:
        user = client.get_user("octocat")
    assert user["login"] == "octocat"
    assert route.call_count == 2


def test_parse_link_header() -> None:
    header = (
        '<https://api.github.com/resource?page=2>; rel="next", '
        '<https://api.github.com/resource?page=5>; rel="last"'
    )
    links = parse_link_header(header)
    assert links["next"] == "https://api.github.com/resource?page=2"
    assert next_page_url(header) == "https://api.github.com/resource?page=2"
