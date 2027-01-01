"""Connecteur GitHub : lecture de repos et actions issues/PR via l'API REST."""

from __future__ import annotations

import base64
import re
from pathlib import PurePosixPath
from typing import Any

import requests

_REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


class GitHubError(Exception):
    """Erreur remontée par l'API GitHub."""


class GitHubConnector:
    def __init__(
        self,
        token: str,
        api_base: str = "https://api.github.com",
        timeout: float = 30.0,
        session: requests.Session | None = None,
    ):
        if not token or not token.strip():
            raise ValueError(
                "Token GitHub requis (variable d'environnement GITHUB_TOKEN)."
            )
        self._session = session or requests.Session()
        self._session.headers.update(
            {
                "Authorization": f"Bearer {token.strip()}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            }
        )
        self._api_base = api_base.rstrip("/")
        self._timeout = timeout

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        try:
            response = self._session.request(
                method, f"{self._api_base}{path}", timeout=self._timeout, **kwargs
            )
        except requests.RequestException as exc:
            raise GitHubError(f"Erreur réseau vers GitHub : {exc}") from exc
        if response.status_code >= 400:
            detail = "erreur inconnue"
            try:
                detail = response.json().get("message", detail)
            except ValueError:
                detail = response.text[:200] or detail
            raise GitHubError(f"GitHub {response.status_code} sur {path} : {detail}")
        if response.status_code == 204:
            return None
        return response.json()

    @staticmethod
    def _check_repo(repo: str) -> None:
        if not repo or not _REPO_RE.match(repo):
            raise ValueError(
                f"Repository invalide : {repo!r} (format attendu : owner/repo)"
            )

    def list_repos(self, username: str | None = None, per_page: int = 30) -> list[dict]:
        path = "/user/repos" if username is None else f"/users/{username}/repos"
        return self._request(
            "GET", path, params={"per_page": per_page, "sort": "updated"}
        )

    def get_file_content(self, repo: str, path: str, ref: str | None = None) -> str:
        self._check_repo(repo)
        if (
            not path
            or path.startswith("/")
            or ".." in PurePosixPath(path).parts
        ):
            raise ValueError(f"Chemin de fichier invalide : {path!r}")
        params = {"ref": ref} if ref else None
        data = self._request("GET", f"/repos/{repo}/contents/{path}", params=params)
        if isinstance(data, list):
            raise GitHubError(f"{path} dans {repo} est un dossier, pas un fichier.")
        content = data.get("content") or ""
        if data.get("encoding") == "base64" and content:
            return base64.b64decode(content).decode("utf-8", errors="replace")
        return content

    def list_issues(self, repo: str, state: str = "open", per_page: int = 30) -> list[dict]:
        self._check_repo(repo)
        if state not in {"open", "closed", "all"}:
            raise ValueError(f"État invalide : {state!r}")
        return self._request(
            "GET",
            f"/repos/{repo}/issues",
            params={"state": state, "per_page": per_page},
        )

    def create_issue(self, repo: str, title: str, body: str = "") -> dict:
        self._check_repo(repo)
        if not title or not title.strip():
            raise ValueError("Le titre de l'issue ne peut pas être vide.")
        return self._request(
            "POST",
            f"/repos/{repo}/issues",
            json={"title": title.strip(), "body": body},
        )

    def create_pull_request(
        self, repo: str, title: str, head: str, base: str, body: str = ""
    ) -> dict:
        self._check_repo(repo)
        if not title or not title.strip():
            raise ValueError("Le titre de la PR ne peut pas être vide.")
        if not head or not base:
            raise ValueError("Les branches head et base sont requises.")
        return self._request(
            "POST",
            f"/repos/{repo}/pulls",
            json={"title": title.strip(), "head": head, "base": base, "body": body},
        )
