import base64

import pytest
import requests

from app.github_connector import GitHubConnector, GitHubError


class FakeResponse:
    def __init__(self, status_code=200, payload=None, text=""):
        self.status_code = status_code
        self._payload = payload
        self.text = text

    def json(self):
        if self._payload is None:
            raise ValueError("pas de JSON")
        return self._payload


class FakeSession:
    def __init__(self, responses):
        self._responses = list(responses)
        self.headers = {}
        self.calls = []

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        return self._responses.pop(0)


def make_connector(responses):
    session = FakeSession(responses)
    return GitHubConnector("token-123", session=session), session


def test_token_required():
    with pytest.raises(ValueError):
        GitHubConnector("")


def test_authorization_header_is_set():
    _, session = make_connector([])
    assert session.headers["Authorization"] == "Bearer token-123"


def test_list_repos_for_connected_user():
    connector, session = make_connector([FakeResponse(200, [{"name": "demo"}])])
    assert connector.list_repos() == [{"name": "demo"}]
    method, url, _ = session.calls[0]
    assert method == "GET"
    assert url.endswith("/user/repos")


def test_get_file_content_decodes_base64():
    content = base64.b64encode(b"print('hello')").decode()
    connector, _ = make_connector(
        [FakeResponse(200, {"encoding": "base64", "content": content})]
    )
    assert connector.get_file_content("owner/repo", "app/main.py") == "print('hello')"


def test_get_file_content_rejects_invalid_repo_and_path():
    connector, _ = make_connector([])
    with pytest.raises(ValueError):
        connector.get_file_content("pas-un-repo", "README.md")
    with pytest.raises(ValueError):
        connector.get_file_content("owner/repo", "../secret.txt")


def test_create_issue_posts_json_payload():
    connector, session = make_connector([FakeResponse(201, {"number": 1})])
    result = connector.create_issue("owner/repo", " Bug ", "décrit")
    assert result == {"number": 1}
    method, url, kwargs = session.calls[0]
    assert method == "POST"
    assert url.endswith("/repos/owner/repo/issues")
    assert kwargs["json"] == {"title": "Bug", "body": "décrit"}


def test_create_issue_requires_title():
    connector, _ = make_connector([])
    with pytest.raises(ValueError):
        connector.create_issue("owner/repo", "  ")


def test_create_pull_request_posts_json_payload():
    connector, session = make_connector([FakeResponse(201, {"number": 2})])
    connector.create_pull_request("owner/repo", "feat: x", "feature", "main")
    _, _, kwargs = session.calls[0]
    assert kwargs["json"] == {
        "title": "feat: x",
        "head": "feature",
        "base": "main",
        "body": "",
    }


def test_http_error_raises_github_error():
    connector, _ = make_connector([FakeResponse(404, {"message": "Not Found"})])
    with pytest.raises(GitHubError, match="404"):
        connector.list_issues("owner/repo")


def test_network_error_raises_github_error():
    class BrokenSession(FakeSession):
        def request(self, method, url, **kwargs):
            raise requests.ConnectionError("connexion coupée")

    connector = GitHubConnector("t", session=BrokenSession([]))
    with pytest.raises(GitHubError, match="réseau"):
        connector.list_repos()
