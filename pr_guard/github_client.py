"""GitHub App authentication and REST API client."""

from __future__ import annotations

import time
from typing import Any

import httpx
import jwt


def build_app_jwt(app_id: str, private_key_pem: str, now: int | None = None) -> str:
    """Build a short-lived RS256 JWT for GitHub App authentication."""
    issued = int(now if now is not None else time.time())
    payload = {
        "iat": issued - 60,
        "exp": issued + 540,
        "iss": app_id,
    }
    token = jwt.encode(payload, private_key_pem, algorithm="RS256")
    return token if isinstance(token, str) else token.decode("utf-8")


class GitHubAppClient:
    """Async GitHub App API client using httpx."""

    def __init__(
        self,
        *,
        app_id: str,
        private_key_pem: str,
        api_base: str = "https://api.github.com",
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.app_id = app_id
        self.private_key_pem = private_key_pem
        self.api_base = api_base.rstrip("/")
        self.transport = transport

    async def get_installation_token(self, installation_id: int) -> str:
        app_jwt = build_app_jwt(self.app_id, self.private_key_pem)
        headers = {
            "Authorization": f"Bearer {app_jwt}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        async with httpx.AsyncClient(timeout=15.0, transport=self.transport) as client:
            resp = await client.post(
                f"{self.api_base}/app/installations/{installation_id}/access_tokens",
                headers=headers,
            )
            resp.raise_for_status()
            return str(resp.json()["token"])

    async def fetch_pr_diff(self, token: str, repo_full_name: str, pr_number: int) -> str:
        headers = {
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github.v3.diff",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        async with httpx.AsyncClient(timeout=20.0, transport=self.transport) as client:
            resp = await client.get(
                f"{self.api_base}/repos/{repo_full_name}/pulls/{pr_number}",
                headers=headers,
            )
            resp.raise_for_status()
            return resp.text

    async def fetch_repo_file(
        self,
        token: str,
        repo_full_name: str,
        path: str,
        *,
        ref: str | None = None,
    ) -> str | None:
        headers = {
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github.raw+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        params = {"ref": ref} if ref else None
        async with httpx.AsyncClient(timeout=10.0, transport=self.transport) as client:
            resp = await client.get(
                f"{self.api_base}/repos/{repo_full_name}/contents/{path.lstrip('/')}",
                headers=headers,
                params=params,
            )
            if resp.status_code != 200:
                return None
            return resp.text

    async def post_pr_comment(self, token: str, repo_full_name: str, pr_number: int, body: str) -> dict[str, Any]:
        headers = {
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        async with httpx.AsyncClient(timeout=15.0, transport=self.transport) as client:
            resp = await client.post(
                f"{self.api_base}/repos/{repo_full_name}/issues/{pr_number}/comments",
                headers=headers,
                json={"body": body},
            )
            resp.raise_for_status()
            return dict(resp.json())

    async def upsert_pr_comment(
        self,
        token: str,
        repo_full_name: str,
        pr_number: int,
        body: str,
        *,
        marker: str,
    ) -> dict[str, Any]:
        headers = {
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        async with httpx.AsyncClient(timeout=15.0, transport=self.transport) as client:
            list_resp = await client.get(
                f"{self.api_base}/repos/{repo_full_name}/issues/{pr_number}/comments",
                headers=headers,
                params={"per_page": 50},
            )
            if list_resp.status_code == 200:
                existing = list_resp.json()
                if isinstance(existing, list):
                    for item in existing:
                        if marker in str(item.get("body") or "") and item.get("id"):
                            patch_resp = await client.patch(
                                f"{self.api_base}/repos/{repo_full_name}/issues/comments/{item['id']}",
                                headers=headers,
                                json={"body": body},
                            )
                            if patch_resp.status_code < 400:
                                return dict(patch_resp.json())
        return await self.post_pr_comment(token, repo_full_name, pr_number, body)

    async def post_pr_review(
        self,
        token: str,
        repo_full_name: str,
        pr_number: int,
        *,
        commit_id: str,
        body: str,
        comments: list[dict[str, Any]],
        event: str = "COMMENT",
    ) -> dict[str, Any]:
        headers = {
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        payload: dict[str, Any] = {
            "event": event,
            "body": body,
            "comments": comments,
        }
        if commit_id:
            payload["commit_id"] = commit_id
        async with httpx.AsyncClient(timeout=15.0, transport=self.transport) as client:
            resp = await client.post(
                f"{self.api_base}/repos/{repo_full_name}/pulls/{pr_number}/reviews",
                headers=headers,
                json=payload,
            )
            resp.raise_for_status()
            return dict(resp.json())

    async def create_check_run(
        self,
        token: str,
        repo_full_name: str,
        *,
        head_sha: str,
        conclusion: str,
        title: str,
        summary: str,
        annotations: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        headers = {
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        output: dict[str, Any] = {"title": title, "summary": summary}
        if annotations:
            output["annotations"] = annotations[:50]
        async with httpx.AsyncClient(timeout=15.0, transport=self.transport) as client:
            resp = await client.post(
                f"{self.api_base}/repos/{repo_full_name}/check-runs",
                headers=headers,
                json={
                    "name": "PR Guard AI",
                    "head_sha": head_sha,
                    "status": "completed",
                    "conclusion": conclusion,
                    "output": output,
                },
            )
            resp.raise_for_status()
            return dict(resp.json())

    async def add_issue_labels(
        self,
        token: str,
        repo_full_name: str,
        pr_number: int,
        labels: list[str],
    ) -> list[dict[str, Any]]:
        """Apply automatic size/security/test labels to a pull request."""
        if not labels:
            return []
        headers = {
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        async with httpx.AsyncClient(timeout=10.0, transport=self.transport) as client:
            resp = await client.post(
                f"{self.api_base}/repos/{repo_full_name}/issues/{pr_number}/labels",
                headers=headers,
                json={"labels": labels[:10]},
            )
            resp.raise_for_status()
            data = resp.json()
            return list(data) if isinstance(data, list) else []

    async def reply_to_review_comment(
        self,
        token: str,
        repo_full_name: str,
        pr_number: int,
        comment_id: int,
        body: str,
    ) -> dict[str, Any]:
        """Reply directly inside an inline pull request review comment thread."""
        headers = {
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        async with httpx.AsyncClient(timeout=15.0, transport=self.transport) as client:
            resp = await client.post(
                f"{self.api_base}/repos/{repo_full_name}/pulls/{pr_number}/comments/{comment_id}/replies",
                headers=headers,
                json={"body": body},
            )
            resp.raise_for_status()
            return dict(resp.json())
